#!/usr/bin/env python3
"""CVAT for video 1.1 XML parser, serializer, and keyframe interpolation helpers."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import xml.etree.ElementTree as ET


@dataclass
class ShapeSample:
    frame: int
    shape_type: str  # "box" | "polyline" | "polygon"
    coords: list[float] | list[tuple[float, float]]
    outside: int = 0
    occluded: int = 0
    keyframe: int = 1
    z_order: int = 0
    attributes: dict[str, str] = field(default_factory=dict)


@dataclass
class Track:
    track_id: int
    label: str
    source: str = "manual"
    shapes: list[ShapeSample] = field(default_factory=list)

    def active_shapes(self) -> dict[int, ShapeSample]:
        return {s.frame: s for s in self.shapes if s.outside == 0}


@dataclass
class CvatVideoAnnotation:
    task_name: str
    size: int = 20
    width: int = 1280
    height: int = 720
    tracks: list[Track] = field(default_factory=list)


def _parse_points(points_str: str) -> list[tuple[float, float]]:
    pts = []
    for pair in points_str.strip().split(";"):
        pair = pair.strip()
        if not pair:
            continue
        x_s, y_s = pair.split(",")
        pts.append((float(x_s), float(y_s)))
    return pts


def _fmt_points(pts: list[tuple[float, float]]) -> str:
    return ";".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def read_cvat_xml(path: Path, include_outside: bool = False) -> CvatVideoAnnotation:
    tree = ET.parse(path)
    root = tree.getroot()
    task_name = root.findtext("./meta/task/name", default=path.stem)
    size = int(root.findtext("./meta/task/size", default="20"))
    w = int(root.findtext("./meta/task/original_size/width", default="1280"))
    h = int(root.findtext("./meta/task/original_size/height", default="720"))

    tracks: list[Track] = []
    for tr_el in root.findall("track"):
        tid = int(tr_el.attrib["id"])
        label = tr_el.attrib["label"]
        source = tr_el.attrib.get("source", "manual")
        shapes: list[ShapeSample] = []
        for child in tr_el:
            tag = child.tag
            if tag not in ("box", "polyline", "polygon"):
                continue
            outside = int(child.attrib.get("outside", "0"))
            if outside == 1 and not include_outside:
                continue
            frame = int(child.attrib["frame"])
            occluded = int(child.attrib.get("occluded", "0"))
            keyframe = int(child.attrib.get("keyframe", "1"))
            z_order = int(child.attrib.get("z_order", "0"))
            if tag == "box":
                coords: list[float] | list[tuple[float, float]] = [
                    float(child.attrib["xtl"]),
                    float(child.attrib["ytl"]),
                    float(child.attrib["xbr"]),
                    float(child.attrib["ybr"]),
                ]
            else:
                coords = _parse_points(child.attrib["points"])
            attrs = {}
            for attr_el in child.findall("attribute"):
                attrs[attr_el.attrib["name"]] = (attr_el.text or "").strip()
            shapes.append(
                ShapeSample(
                    frame=frame,
                    shape_type=tag,
                    coords=coords,
                    outside=outside,
                    occluded=occluded,
                    keyframe=keyframe,
                    z_order=z_order,
                    attributes=attrs,
                )
            )
        shapes.sort(key=lambda s: s.frame)
        tracks.append(Track(track_id=tid, label=label, source=source, shapes=shapes))

    return CvatVideoAnnotation(
        task_name=task_name,
        size=size,
        width=w,
        height=h,
        tracks=tracks,
    )


def write_cvat_xml(ann: CvatVideoAnnotation, out_path: Path) -> None:
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(root, "meta")
    task = ET.SubElement(meta, "task")
    ET.SubElement(task, "name").text = ann.task_name
    ET.SubElement(task, "size").text = str(ann.size)
    ET.SubElement(task, "mode").text = "interpolation"
    orig = ET.SubElement(task, "original_size")
    ET.SubElement(orig, "width").text = str(ann.width)
    ET.SubElement(orig, "height").text = str(ann.height)

    for tr in sorted(ann.tracks, key=lambda t: t.track_id):
        tr_el = ET.SubElement(
            root,
            "track",
            {"id": str(tr.track_id), "label": tr.label, "source": tr.source},
        )
        for s in sorted(tr.shapes, key=lambda x: x.frame):
            attrib = {
                "frame": str(s.frame),
                "outside": str(s.outside),
                "occluded": str(s.occluded),
                "keyframe": str(s.keyframe),
                "z_order": str(s.z_order),
            }
            if s.shape_type == "box":
                x1, y1, x2, y2 = s.coords  # type: ignore[misc]
                attrib.update(
                    {
                        "xtl": f"{x1:.2f}",
                        "ytl": f"{y1:.2f}",
                        "xbr": f"{x2:.2f}",
                        "ybr": f"{y2:.2f}",
                    }
                )
            else:
                attrib["points"] = _fmt_points(s.coords)  # type: ignore[arg-type]

            sh_el = ET.SubElement(tr_el, s.shape_type, attrib)
            for k, v in sorted(s.attributes.items()):
                a_el = ET.SubElement(sh_el, "attribute", {"name": k})
                a_el.text = v

    ET.indent(root, space="  ")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(out_path, encoding="utf-8", xml_declaration=True)


def interpolate_box_track(
    keyframes: dict[int, list[float]],
    attrs_by_frame: dict[int, dict[str, str]],
    occluded_frames: set[int] | None = None,
    end_outside_frame: int | None = None,
) -> list[ShapeSample]:
    """Linearly interpolate box coordinates across frames between sorted keyframes."""
    occluded_frames = occluded_frames or set()
    sorted_kf = sorted(keyframes.keys())
    if not sorted_kf:
        return []
    samples: list[ShapeSample] = []
    f_start, f_end = sorted_kf[0], sorted_kf[-1]
    for f in range(f_start, f_end + 1):
        if f in keyframes:
            box = list(keyframes[f])
            is_kf = 1
        else:
            prev_f = max(k for k in sorted_kf if k < f)
            next_f = min(k for k in sorted_kf if k > f)
            t = (f - prev_f) / float(next_f - prev_f)
            b0, b1 = keyframes[prev_f], keyframes[next_f]
            box = [b0[i] + t * (b1[i] - b0[i]) for i in range(4)]
            is_kf = 0
        attrs = attrs_by_frame.get(f) or attrs_by_frame.get(
            max(k for k in attrs_by_frame if k <= f), {}
        )
        samples.append(
            ShapeSample(
                frame=f,
                shape_type="box",
                coords=box,
                outside=0,
                occluded=1 if f in occluded_frames else 0,
                keyframe=is_kf,
                attributes=dict(attrs),
            )
        )
    if end_outside_frame is not None and end_outside_frame > f_end:
        last_s = samples[-1]
        samples.append(
            ShapeSample(
                frame=end_outside_frame,
                shape_type="box",
                coords=list(last_s.coords),
                outside=1,
                occluded=0,
                keyframe=1,
                attributes=dict(last_s.attributes),
            )
        )
    return samples


def interpolate_points_track(
    shape_type: str,
    keyframes: dict[int, list[tuple[float, float]]],
    attrs_by_frame: dict[int, dict[str, str]],
    occluded_frames: set[int] | None = None,
    end_outside_frame: int | None = None,
) -> list[ShapeSample]:
    """Linearly interpolate polyline/polygon coordinates across frames (equal vertex count)."""
    occluded_frames = occluded_frames or set()
    sorted_kf = sorted(keyframes.keys())
    if not sorted_kf:
        return []
    samples: list[ShapeSample] = []
    f_start, f_end = sorted_kf[0], sorted_kf[-1]
    for f in range(f_start, f_end + 1):
        if f in keyframes:
            pts = list(keyframes[f])
            is_kf = 1
        else:
            prev_f = max(k for k in sorted_kf if k < f)
            next_f = min(k for k in sorted_kf if k > f)
            t = (f - prev_f) / float(next_f - prev_f)
            p0, p1 = keyframes[prev_f], keyframes[next_f]
            if len(p0) == len(p1):
                pts = [
                    (p0[i][0] + t * (p1[i][0] - p0[i][0]), p0[i][1] + t * (p1[i][1] - p0[i][1]))
                    for i in range(len(p0))
                ]
            else:
                pts = list(p0)
            is_kf = 0
        attrs = attrs_by_frame.get(f) or attrs_by_frame.get(
            max(k for k in attrs_by_frame if k <= f), {}
        )
        samples.append(
            ShapeSample(
                frame=f,
                shape_type=shape_type,
                coords=pts,
                outside=0,
                occluded=1 if f in occluded_frames else 0,
                keyframe=is_kf,
                attributes=dict(attrs),
            )
        )
    if end_outside_frame is not None and end_outside_frame > f_end:
        last_s = samples[-1]
        samples.append(
            ShapeSample(
                frame=end_outside_frame,
                shape_type=shape_type,
                coords=list(last_s.coords),
                outside=1,
                occluded=0,
                keyframe=1,
                attributes=dict(last_s.attributes),
            )
        )
    return samples
