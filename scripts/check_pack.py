"""Check the files and references of a complete Blender modeling reference pack."""

import argparse
import csv
import json
import stat
import struct
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_FRAMES = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
DIMENSION_COLUMNS = ("id", "feature", "value", "unit", "basis", "source", "status")


def image_dimensions(path):
    with path.open("rb") as stream:
        signature = stream.read(8)
        if signature == PNG_SIGNATURE:
            header = stream.read(21)
            if len(header) != 21 or header[:8] != b"\x00\x00\x00\x0dIHDR":
                raise ValueError("PNG lacks a complete IHDR")
            return struct.unpack(">II", header[8:16])
        if signature[:2] != b"\xff\xd8":
            raise ValueError("expected PNG or JPEG")

        file_size = path.stat().st_size
        stream.seek(2)
        while stream.tell() < file_size:
            if stream.read(1) != b"\xff":
                raise ValueError("invalid JPEG marker")
            marker = stream.read(1)
            while marker == b"\xff":
                marker = stream.read(1)
            if not marker or marker in {b"\x00", b"\xd9", b"\xda"}:
                break
            length_bytes = stream.read(2)
            if len(length_bytes) != 2:
                break
            length = int.from_bytes(length_bytes, "big")
            end = stream.tell() + length - 2
            if length < 2 or end > file_size:
                raise ValueError("invalid JPEG segment length")
            if marker[0] in JPEG_FRAMES:
                frame = stream.read(5)
                if length < 8 or len(frame) != 5:
                    raise ValueError("incomplete JPEG frame header")
                height, width = struct.unpack(">HH", frame[1:])
                return width, height
            stream.seek(end)
    raise ValueError("JPEG lacks a frame header")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


class PackChecker:
    def __init__(self, root):
        self.root = root
        self.issues = []
        self.checked_files = set()

    def issue(self, field, message):
        self.issues.append(f"{field}: {message}")

    def object(self, value, field):
        if isinstance(value, dict):
            return value
        self.issue(field, "expected an object")
        return {}

    def array(self, value, field):
        if isinstance(value, list):
            return value
        self.issue(field, "expected an array")
        return []

    def string(self, value, field):
        if isinstance(value, str) and value.strip():
            return value
        self.issue(field, "expected a nonempty string")
        return None

    def choice(self, value, field, choices):
        if value not in choices:
            self.issue(field, f"expected one of {', '.join(choices)}")

    def file(self, value, field, *, image=False):
        name = self.string(value, field)
        if name is None:
            return None
        relative = PurePosixPath(name.replace("\\", "/"))
        if relative.is_absolute() or ".." in relative.parts or ":" in name or "\x00" in name:
            self.issue(field, "expected a path inside the pack, relative to the manifest")
            return None
        try:
            path = self.root.joinpath(*relative.parts).resolve(strict=True)
            if not path.is_relative_to(self.root):
                self.issue(field, "resolved path leaves the pack")
                return None
            info = path.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
                self.issue(field, "expected a nonempty regular file")
                return None
            if image:
                if info.st_size > 2 * 1024 * 1024:
                    raise ValueError("image exceeds 2 MiB")
                width, height = image_dimensions(path)
                if width <= 0 or height <= 0:
                    raise ValueError("image dimensions must be positive")
                if max(width, height) > 2048:
                    raise ValueError("image longest edge exceeds 2048 px")
        except (OSError, ValueError, RuntimeError) as error:
            self.issue(field, f"cannot read {name!r}: {error}")
            return None
        self.checked_files.add(path.relative_to(self.root).as_posix())
        return path

    def unique(self, value, seen, field):
        if value is None:
            return
        if value in seen:
            self.issue(field, "duplicate entry")
        seen.add(value)

    def link_hero(self, section, field, hero_name):
        reference = self.string(section.get("hero_ref"), f"{field}.hero_ref")
        if reference is not None and reference != hero_name:
            self.issue(f"{field}.hero_ref", "must match hero.path")

    def approved_file(self, value, field, *, image=False):
        section = self.object(value, field)
        self.choice(section.get("approval"), f"{field}.approval", ("user", "delegated", "previous"))
        return section, self.file(section.get("path"), f"{field}.path", image=image)

    def view_items(self, value, field):
        ids = set()
        files = set()
        for index, value in enumerate(self.array(value, field)):
            label = f"{field}[{index}]"
            item = self.object(value, label)
            self.unique(self.string(item.get("id"), f"{label}.id"), ids, f"{label}.id")
            self.unique(self.file(item.get("path"), f"{label}.path", image=True),
                        files, f"{label}.path")
        return ids, files

    def views(self, value, route, hero_name):
        views = self.object(value, "views")
        self.link_hero(views, "views", hero_name)
        files = set()
        if route in ("manual", "both") or "manual" in views:
            ids, files = self.view_items(views.get("manual"), "views.manual")
            missing = {"front", "back", "main_side"} - ids
            if len(ids) < 4 or missing:
                self.issue("views.manual", "expected at least four named views including front, back and main_side")
            self.file(views.get("overview"), "views.overview", image=True)
        elif "overview" in views:
            self.file(views["overview"], "views.overview", image=True)

        if route in ("image_to_3d", "both") or "image_to_3d" in views:
            section = self.object(views.get("image_to_3d"), "views.image_to_3d")
            self.string(section.get("consumer"), "views.image_to_3d.consumer")
            ids, consumer_files = self.view_items(section.get("items"), "views.image_to_3d.items")
            if not ids:
                self.issue("views.image_to_3d.items", "expected at least one named input")
            files.update(consumer_files)
        return files

    def dimension_row(self, row, field, ids):
        self.unique(self.string(row["id"], f"{field}.id"), ids, f"{field}.id")
        self.string(row["feature"], f"{field}.feature")
        status = row["status"].strip()
        self.choice(status, f"{field}.status", ("confirmed", "nominal", "pending"))
        required = status in ("confirmed", "nominal")
        if required:
            for name in ("unit", "basis", "source"):
                self.string(row[name], f"{field}.{name}")
        value = row["value"].strip()
        if value or required:
            try:
                number = Decimal(value)
                if not number.is_finite() or number < 0:
                    raise InvalidOperation
            except InvalidOperation:
                self.issue(f"{field}.value", "expected a finite number greater than or equal to zero")

    def dimensions(self, value, hero_name):
        section = self.object(value, "dimensions")
        self.link_hero(section, "dimensions", hero_name)
        self.file(section.get("image"), "dimensions.image", image=True)
        table = self.file(section.get("table"), "dimensions.table")
        if table is None:
            return
        ids = set()
        try:
            with table.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream, strict=True)
                if tuple(reader.fieldnames or ()) != DIMENSION_COLUMNS:
                    self.issue("dimensions.table", f"expected CSV columns {','.join(DIMENSION_COLUMNS)}")
                    return
                for row in reader:
                    field = f"dimensions.table row {reader.line_num}"
                    if None in row or any(value is None for value in row.values()):
                        self.issue(field, "row has the wrong number of columns")
                        continue
                    self.dimension_row(row, field, ids)
                if not ids:
                    self.issue("dimensions.table", "expected at least one named dimension or pending item")
        except (OSError, UnicodeError, csv.Error) as error:
            self.issue("dimensions.table", f"cannot read UTF-8 CSV: {error}")

    def details(self, value, hero_name, source_files):
        section = self.object(value, "details")
        self.link_hero(section, "details", hero_name)
        items = self.array(section.get("items"), "details.items")
        if items or "overview" in section:
            self.file(section.get("overview"), "details.overview", image=True)
        if not items:
            self.string(section.get("none_reason"), "details.none_reason")
        ids = set()
        files = set()
        for index, value in enumerate(items):
            label = f"details.items[{index}]"
            item = self.object(value, label)
            self.unique(self.string(item.get("id"), f"{label}.id"), ids, f"{label}.id")
            self.unique(self.file(item.get("path"), f"{label}.path", image=True),
                        files, f"{label}.path")
            source = self.file(item.get("view_ref"), f"{label}.view_ref", image=True)
            if source is not None and source not in source_files:
                self.issue(f"{label}.view_ref", "must identify a hero, supplement or view image in this pack")
            self.string(item.get("provenance"), f"{label}.provenance")

    def manifest(self, value):
        manifest = self.object(value, "manifest")
        version = manifest.get("schema_version")
        if type(version) is not int or version != 1:
            self.issue("schema_version", "expected integer 1")
        for field in ("asset_id", "asset_type", "revision"):
            self.string(manifest.get(field), field)
        route = manifest.get("route")
        self.choice(route, "route", ("manual", "image_to_3d", "both"))

        self.approved_file(manifest.get("brief"), "brief")
        hero, hero_file = self.approved_file(manifest.get("hero"), "hero", image=True)
        hero_name = hero.get("path")
        source_files = {hero_file} if hero_file is not None else set()
        for index, value in enumerate(self.array(hero.get("supplements", []), "hero.supplements")):
            field = f"hero.supplements[{index}]"
            self.unique(self.file(value, field, image=True), source_files, field)
        source_files.update(self.views(manifest.get("views"), route, hero_name))
        self.dimensions(manifest.get("dimensions"), hero_name)
        self.details(manifest.get("details"), hero_name, source_files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="manifest.json in the pack root")
    args = parser.parse_args()

    try:
        checker = PackChecker(args.manifest.parent.resolve())
        with args.manifest.open(encoding="utf-8-sig") as stream:
            manifest = json.load(stream, object_pairs_hook=unique_object)
    except (OSError, ValueError, RuntimeError) as error:
        result = {"status": "fail", "issues": [f"manifest: {error}"], "checked_files": []}
    else:
        checker.manifest(manifest)
        result = {
            "status": "fail" if checker.issues else "pass",
            "issues": checker.issues,
            "checked_files": sorted(checker.checked_files),
        }

    print(json.dumps(result, indent=2))
    return int(result["status"] == "fail")


if __name__ == "__main__":
    sys.exit(main())
