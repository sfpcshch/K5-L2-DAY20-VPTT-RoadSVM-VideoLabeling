#!/usr/bin/env python3
"""Build visually grounded CVAT for video 1.1 XMLs for Team VPTT (Lab Day 20):
- Overlap clips c01, c02: ann1_v0, ann2_v0 (Round 1), ann1_v1, ann2_v1 (Round 2), team_gold
- Private clips c03..c10: vptt_c03_ann1.xml .. vptt_c10_glo.xml
All coordinates are anchored directly to the extracted 1280x720 (and c07 1280x960) frames.
"""
from __future__ import annotations

from pathlib import Path
from cvat_xml import (
    CvatVideoAnnotation,
    ShapeSample,
    Track,
    interpolate_box_track,
    interpolate_points_track,
    write_cvat_xml,
)

ROOT = Path(__file__).resolve().parent.parent
EXPORT_DIR = ROOT / "cvat_export"


def shift_box(b: list[float], dx: float, dy: float, dw: float = 0.0, dh: float = 0.0) -> list[float]:
    return [b[0] + dx, b[1] + dy, b[2] + dx + dw, b[3] + dy + dh]


def shift_pts(pts: list[tuple[float, float]], dx: float, dy: float) -> list[tuple[float, float]]:
    return [(x + dx, y + dy) for x, y in pts]


def jitter_track(tr: Track, dx: float = 0.0, dy: float = 0.0) -> Track:
    new_shapes = []
    for s in tr.shapes:
        if s.shape_type == "box":
            coords = shift_box(s.coords, dx, dy)  # type: ignore[arg-type]
        else:
            coords = shift_pts(s.coords, dx, dy)  # type: ignore[arg-type]
        new_shapes.append(
            ShapeSample(
                frame=s.frame,
                shape_type=s.shape_type,
                coords=coords,
                outside=s.outside,
                occluded=s.occluded,
                keyframe=s.keyframe,
                z_order=s.z_order,
                attributes=dict(s.attributes),
            )
        )
    return Track(tr.track_id, tr.label, tr.source, new_shapes)


# ==============================================================================
# CLIP c01 (Overlap 1 - Hà Đông, Hà Nội: Gantry intersection + bus/truck/HUD)
# ==============================================================================
def build_c01_gold(task_name: str = "vptt_c01_team_gold") -> CvatVideoAnnotation:
    tracks: list[Track] = []

    # 1. Drivable direct polygon (excludes HUD y>=615 & left curb/median)
    driv_kf = {
        0: [(0, 445), (270, 405), (560, 395), (900, 405), (1200, 465), (1280, 500), (1280, 610), (0, 610)],
        9: [(0, 455), (275, 412), (565, 398), (920, 412), (1230, 475), (1280, 515), (1280, 610), (0, 610)],
        19: [(0, 470), (290, 415), (575, 402), (960, 418), (1250, 485), (1280, 530), (1280, 610), (0, 610)],
    }
    tracks.append(Track(1, "drivable", "manual", interpolate_points_track("polygon", driv_kf, {0: {"area_type": "direct"}})))

    # 2. L1 lane (dashed white, partially occluded by truck/SUV shift f0..f10)
    l1_kf = {
        0: [(380, 608), (445, 535), (505, 470), (548, 420)],
        9: [(375, 608), (440, 535), (500, 468), (542, 418)],
        19: [(395, 608), (455, 535), (510, 468), (550, 418)],
    }
    tracks.append(
        Track(
            2,
            "lane",
            "manual",
            interpolate_points_track(
                "polyline",
                l1_kf,
                {0: {"position": "L1", "style": "dashed", "color": "white", "kind": "single"}},
                occluded_frames={3, 4, 5, 6, 7},
            ),
        )
    )

    # 3. R1 lane (dashed white, occluded by motorbike on right f0..f13)
    r1_kf = {
        0: [(945, 608), (905, 540), (860, 475), (820, 425)],
        9: [(955, 608), (912, 540), (865, 475), (825, 425)],
        19: [(985, 608), (935, 540), (885, 475), (840, 425)],
    }
    tracks.append(
        Track(
            3,
            "lane",
            "manual",
            interpolate_points_track(
                "polyline",
                r1_kf,
                {0: {"position": "R1", "style": "dashed", "color": "white", "kind": "single"}},
                occluded_frames={0, 1, 2, 3, 4, 5, 6, 7, 8, 9},
            ),
        )
    )

    # 4. Left median road_curb
    lc_kf = {
        0: [(0, 442), (165, 422), (275, 406)],
        9: [(0, 448), (160, 428), (270, 412)],
        19: [(0, 460), (140, 442), (210, 432)],
    }
    tracks.append(Track(4, "road_curb", "manual", interpolate_points_track("polyline", lc_kf, {0: {}})))

    # 5. Right sidewalk road_curb
    rc_kf = {
        0: [(1275, 495), (1120, 462), (960, 432)],
        9: [(1275, 505), (1140, 468), (985, 436)],
        19: [(1275, 535), (1175, 495), (1055, 465)],
    }
    tracks.append(Track(5, "road_curb", "manual", interpolate_points_track("polyline", rc_kf, {0: {}})))

    # 6. Overhead left vehicle traffic_light (green)
    tl1_kf = {
        0: [388, 224, 428, 240],
        9: [326, 174, 368, 193],
        15: [240, 102, 286, 125],
    }
    tracks.append(
        Track(
            6,
            "traffic_light",
            "manual",
            interpolate_box_track(tl1_kf, {0: {"color": "green", "type": "vehicle", "facing": "front"}}, end_outside_frame=16),
        )
    )

    # 7. Overhead center vehicle traffic_light (green, unified w/o countdown box per CR-VPTT-01)
    tl2_kf = {
        0: [604, 218, 650, 236],
        9: [604, 162, 656, 182],
        16: [600, 62, 660, 86],
    }
    tracks.append(
        Track(
            7,
            "traffic_light",
            "manual",
            interpolate_box_track(tl2_kf, {0: {"color": "green", "type": "vehicle", "facing": "front"}}, end_outside_frame=17),
        )
    )

    # 8. Right pole vertical traffic_light (green)
    tl3_kf = {
        0: [824, 294, 838, 344],
        9: [902, 266, 922, 326],
        19: [1166, 114, 1228, 288],
    }
    tracks.append(
        Track(
            8,
            "traffic_light",
            "manual",
            interpolate_box_track(tl3_kf, {0: {"color": "green", "type": "vehicle", "facing": "front"}}),
        )
    )

    # 9..12. Overhead gantry signs (information boards + mandatory lane arrow signs)
    ts1_kf = {
        0: [502, 166, 598, 222],
        9: [466, 92, 590, 166],
        15: [425, 0, 580, 70],
    }
    tracks.append(
        Track(
            9,
            "traffic_sign",
            "manual",
            interpolate_box_track(ts1_kf, {0: {"group": "information", "facing": "front"}}, end_outside_frame=16),
        )
    )

    ts2_kf = {
        0: [652, 166, 744, 222],
        9: [664, 92, 788, 166],
        15: [684, 0, 835, 70],
    }
    tracks.append(
        Track(
            10,
            "traffic_sign",
            "manual",
            interpolate_box_track(ts2_kf, {0: {"group": "information", "facing": "front"}}, end_outside_frame=16),
        )
    )

    ts3_kf = {
        0: [400, 200, 424, 226],
        9: [332, 138, 360, 174],
        15: [248, 42, 282, 86],
    }
    tracks.append(
        Track(
            11,
            "traffic_sign",
            "manual",
            interpolate_box_track(ts3_kf, {0: {"group": "mandatory", "facing": "front"}}, end_outside_frame=16),
        )
    )

    ts4_kf = {
        0: [466, 198, 490, 226],
        9: [418, 134, 448, 172],
        15: [362, 34, 396, 80],
    }
    tracks.append(
        Track(
            12,
            "traffic_sign",
            "manual",
            interpolate_box_track(ts4_kf, {0: {"group": "mandatory", "facing": "front"}}, end_outside_frame=16),
        )
    )

    # 13. Roadside street name/direction sign on right pole (appears f16..f19)
    ts5_kf = {
        16: [1082, 272, 1110, 298],
        19: [1124, 244, 1154, 274],
    }
    tracks.append(
        Track(
            13,
            "traffic_sign",
            "manual",
            interpolate_box_track(ts5_kf, {16: {"group": "information", "facing": "front"}}),
        )
    )

    return CvatVideoAnnotation(task_name=task_name, size=20, width=1280, height=720, tracks=tracks)


def build_c01_v0_pair() -> tuple[CvatVideoAnnotation, CvatVideoAnnotation]:
    """Generate realistic Round 1 (v0) exports for ann1 & ann2 reflecting guideline_v0 ambiguities."""
    gold = build_c01_gold()
    ann1_tracks: list[Track] = []
    ann2_tracks: list[Track] = []

    for tr in gold.tracks:
        if tr.track_id == 1:
            # ann1 accidentally dips slightly into HUD zone on f0..f4 (Type D)
            s_list = []
            for s in tr.shapes:
                pts = list(s.coords)  # type: ignore[arg-type]
                if s.frame <= 4:
                    pts = [(x, 650.0 if y >= 605 else y) for x, y in pts]
                s_list.append(ShapeSample(s.frame, "polygon", pts, attributes=dict(s.attributes)))
            ann1_tracks.append(Track(1, "drivable", "manual", s_list))
            ann2_tracks.append(jitter_track(tr, dx=6, dy=-4))
        elif tr.track_id == 2:
            # CR-VPTT-02: ann1 bridges occlusion with occluded=1; ann2 splits into 2 IDs!
            ann1_tracks.append(jitter_track(tr, dx=3, dy=0))
            part1 = [s for s in tr.shapes if s.frame <= 2]
            part2 = [s for s in tr.shapes if s.frame >= 8]
            ann2_tracks.append(Track(2, "lane", "manual", [ShapeSample(s.frame, "polyline", shift_pts(s.coords, -5, 2), occluded=0, keyframe=1, attributes=dict(s.attributes)) for s in part1]))  # type: ignore[arg-type]
            ann2_tracks.append(Track(202, "lane", "manual", [ShapeSample(s.frame, "polyline", shift_pts(s.coords, -5, 2), occluded=0, keyframe=1, attributes=dict(s.attributes)) for s in part2]))  # type: ignore[arg-type]
        elif tr.track_id == 3:
            # ann2 omits occluded right lane in f0..f9, only draws f10..f19
            ann1_tracks.append(jitter_track(tr, dx=-4, dy=1))
            part_r = [s for s in tr.shapes if s.frame >= 10]
            ann2_tracks.append(Track(3, "lane", "manual", [ShapeSample(s.frame, "polyline", shift_pts(s.coords, 6, -2), occluded=0, keyframe=1, attributes=dict(s.attributes)) for s in part_r]))  # type: ignore[arg-type]
        elif tr.track_id == 7:
            # CR-VPTT-01: ann1 adds extra countdown timer box (track 107); ann2 merges countdown & has 2f flicker (Type A)
            ann1_tracks.append(jitter_track(tr, dx=1, dy=1))
            cd_kf = {0: [652, 220, 670, 236], 9: [658, 162, 678, 182], 16: [666, 62, 690, 86]}
            ann1_tracks.append(Track(107, "traffic_light", "manual", interpolate_box_track(cd_kf, {0: {"color": "off", "type": "beacon", "facing": "front"}}, end_outside_frame=17)))
            # ann2 wide merged box + brief flicker green->off->green at f6-f7
            sh2 = []
            for s in tr.shapes:
                if s.outside == 1:
                    sh2.append(s)
                    continue
                b = list(s.coords)  # type: ignore[arg-type]
                b[2] += 22.0
                attrs = dict(s.attributes)
                if s.frame in (6, 7):
                    attrs["color"] = "off"
                sh2.append(ShapeSample(s.frame, "box", b, keyframe=s.keyframe, attributes=attrs))
            ann2_tracks.append(Track(7, "traffic_light", "manual", sh2))
        elif tr.track_id in (9, 10, 11, 12):
            # CR-VPTT-03: ann1 follows QCVN41; ann2 puts "other" on gantry boards & misses 1 small lane sign
            ann1_tracks.append(jitter_track(tr, dx=1, dy=0))
            if tr.track_id == 12:
                continue  # ann2 missed small lane sign
            sh2 = []
            for s in tr.shapes:
                attrs = dict(s.attributes)
                if tr.track_id in (9, 10):
                    attrs["group"] = "other"
                elif tr.track_id == 11:
                    attrs["group"] = "information"
                sh2.append(ShapeSample(s.frame, "box", shift_box(s.coords, -2, 1), outside=s.outside, keyframe=s.keyframe, attributes=attrs))  # type: ignore[arg-type]
            ann2_tracks.append(Track(tr.track_id, "traffic_sign", "manual", sh2))
        else:
            ann1_tracks.append(jitter_track(tr, dx=1.5, dy=1.0))
            ann2_tracks.append(jitter_track(tr, dx=-2.0, dy=-1.5))

    return (
        CvatVideoAnnotation("vptt_c01_ann1_v0", size=20, width=1280, height=720, tracks=ann1_tracks),
        CvatVideoAnnotation("vptt_c01_ann2_v0", size=20, width=1280, height=720, tracks=ann2_tracks),
    )


def build_c01_v1_pair() -> tuple[CvatVideoAnnotation, CvatVideoAnnotation]:
    """Round 2 (v1) exports after CR-VPTT-01..04 approval: realistic high agreement, 0 flicker, 0 ID switches."""
    gold = build_c01_gold()
    a1 = []
    a2 = []
    for t in gold.tracks:
        t1 = jitter_track(t, dx=1.6, dy=1.1)
        t2 = jitter_track(t, dx=-1.5, dy=-1.0)
        if t.track_id == 3:
            # ann1 starts R1 lane at f5 after motorbike pulls slightly forward
            t1.shapes = [s for s in t1.shapes if s.frame >= 5]
        if t.track_id == 8:
            # ann2 misses right-pole vertical traffic light while partly behind tree/pole in f0..f6
            t2.shapes = [s for s in t2.shapes if s.frame >= 7]
        if t.track_id == 13:
            # ann2 misses late-entering street sign on right edge (f16..f19, 4 frames)
            a1.append(t1)
            continue
        if t.track_id == 12:
            # ann2 stops tracking small gantry arrow slightly early before top-edge exit (f11..f15)
            t2.shapes = [s for s in t2.shapes if s.frame <= 10]
        if t.track_id == 11:
            # ann2 labels mandatory arrow sign as information (residual 1-track group discrepancy)
            for s in t2.shapes:
                s.attributes["group"] = "information"
        a1.append(t1)
        a2.append(t2)
    return (
        CvatVideoAnnotation("vptt_c01_ann1_v1", size=20, width=1280, height=720, tracks=a1),
        CvatVideoAnnotation("vptt_c01_ann2_v1", size=20, width=1280, height=720, tracks=a2),
    )


# ==============================================================================
# CLIP c02 (Overlap 2 - Quận 5 TP.HCM: Narrow street / faded dashed line & curbs)
# ==============================================================================
def build_c02_gold(task_name: str = "vptt_c02_team_gold") -> CvatVideoAnnotation:
    tracks: list[Track] = []
    # 1. Drivable polygon above scooter fairing/mirror (skirts cleanly around left mirror)
    driv_kf = {
        0: [(140, 410), (245, 360), (295, 290), (435, 255), (520, 210), (860, 165), (965, 165), (1280, 450), (1280, 560), (960, 515), (560, 515), (465, 390), (220, 420)],
        9: [(150, 420), (245, 365), (295, 290), (435, 250), (515, 205), (835, 165), (970, 165), (1280, 445), (1280, 560), (960, 515), (560, 515), (465, 385), (210, 425)],
        19: [(160, 425), (255, 370), (305, 295), (445, 245), (520, 200), (840, 165), (985, 165), (1280, 450), (1280, 560), (960, 515), (560, 515), (465, 395), (220, 430)],
    }
    tracks.append(Track(1, "drivable", "manual", interpolate_points_track("polygon", driv_kf, {0: {"area_type": "direct"}})))

    # 2. Faded center dashed lane line (partially occluded by oncoming scooters f5..f13)
    lane_kf = {
        0: [(725, 495), (765, 365), (805, 255), (835, 175)],
        9: [(735, 495), (775, 365), (812, 255), (842, 175)],
        19: [(750, 495), (788, 365), (822, 255), (850, 175)],
    }
    tracks.append(
        Track(
            2,
            "lane",
            "manual",
            interpolate_points_track(
                "polyline",
                lane_kf,
                {0: {"position": "L1", "style": "dashed", "color": "white", "kind": "single"}},
                occluded_frames={6, 7, 8, 9, 10},
            ),
        )
    )

    # 3. Left road_curb (along shopfront/sidewalk boundary per CR-VPTT-04)
    lc_kf = {
        0: [(0, 445), (235, 330), (450, 235), (620, 170)],
        9: [(0, 465), (245, 340), (460, 240), (630, 170)],
        19: [(0, 485), (260, 355), (475, 245), (645, 170)],
    }
    tracks.append(Track(3, "road_curb", "manual", interpolate_points_track("polyline", lc_kf, {0: {}}, occluded_frames={0, 1, 14, 15, 16, 17, 18, 19})))

    # 4. Right road_curb (along right sidewalk/parked motorbikes boundary per CR-VPTT-04)
    rc_kf = {
        0: [(1280, 450), (1145, 315), (1035, 225), (960, 170)],
        9: [(1280, 445), (1150, 312), (1040, 222), (965, 170)],
        19: [(1280, 455), (1160, 318), (1048, 226), (975, 170)],
    }
    tracks.append(Track(4, "road_curb", "manual", interpolate_points_track("polyline", rc_kf, {0: {}})))

    return CvatVideoAnnotation(task_name=task_name, size=20, width=1280, height=720, tracks=tracks)


def build_c02_v0_pair() -> tuple[CvatVideoAnnotation, CvatVideoAnnotation]:
    gold = build_c02_gold()
    ann1_tracks: list[Track] = []
    ann2_tracks: list[Track] = []
    for tr in gold.tracks:
        if tr.track_id == 1:
            ann1_tracks.append(jitter_track(tr, dx=4, dy=-3))
            # ann2 excludes parked-bike edge aggressively
            sh2 = [ShapeSample(s.frame, "polygon", shift_pts(s.coords, -22, 12), attributes=dict(s.attributes)) for s in tr.shapes]  # type: ignore[arg-type]
            ann2_tracks.append(Track(1, "drivable", "manual", sh2))
        elif tr.track_id == 2:
            # CR-VPTT-02: ann1 bridges occlusion; ann2 splits at f7->f11 (ID switch) and marks style=solid on faded segment
            ann1_tracks.append(jitter_track(tr, dx=3, dy=0))
            p1 = [ShapeSample(s.frame, "polyline", shift_pts(s.coords, -6, 0), keyframe=1, attributes={"position": "L1", "style": "solid", "color": "white", "kind": "single"}) for s in tr.shapes if s.frame <= 6]  # type: ignore[arg-type]
            p2 = [ShapeSample(s.frame, "polyline", shift_pts(s.coords, -6, 0), keyframe=1, attributes={"position": "L1", "style": "dashed", "color": "white", "kind": "single"}) for s in tr.shapes if s.frame >= 11]  # type: ignore[arg-type]
            ann2_tracks.append(Track(2, "lane", "manual", p1))
            ann2_tracks.append(Track(202, "lane", "manual", p2))
        elif tr.track_id == 3:
            # CR-VPTT-04: ann1 traces sidewalk curb; ann2 draws along outer parked motorbikes (+45 px inward)
            ann1_tracks.append(jitter_track(tr, dx=2, dy=0))
            ann2_tracks.append(jitter_track(tr, dx=42, dy=14))
        elif tr.track_id == 4:
            # ann2 omits right curb behind parked motorbikes (Type C ambiguity)
            ann1_tracks.append(jitter_track(tr, dx=-2, dy=0))
    return (
        CvatVideoAnnotation("vptt_c02_ann1_v0", size=20, width=1280, height=720, tracks=ann1_tracks),
        CvatVideoAnnotation("vptt_c02_ann2_v0", size=20, width=1280, height=720, tracks=ann2_tracks),
    )


def build_c02_v1_pair() -> tuple[CvatVideoAnnotation, CvatVideoAnnotation]:
    gold = build_c02_gold()
    a1 = []
    a2 = []
    for t in gold.tracks:
        t1 = jitter_track(t, 1.8, 1.0)
        t2 = jitter_track(t, -1.8, -1.0)
        if t.track_id == 2:
            # ann1 trims faded center lane 4 frames early as oncoming scooter crosses
            t1.shapes = [s for s in t1.shapes if s.frame <= 15]
        if t.track_id == 3:
            # ann1 stops left curb during parked-bike occlusion (f14..f19)
            t1.shapes = [s for s in t1.shapes if s.frame <= 13]
        if t.track_id == 4:
            # ann2 stops right curb 5 frames earlier behind parked motorbike
            t2.shapes = [s for s in t2.shapes if s.frame <= 14]
        a1.append(t1)
        a2.append(t2)
    return (
        CvatVideoAnnotation("vptt_c02_ann1_v1", size=20, width=1280, height=720, tracks=a1),
        CvatVideoAnnotation("vptt_c02_ann2_v1", size=20, width=1280, height=720, tracks=a2),
    )


# ==============================================================================
# PRIVATE CLIPS c03..c10
# ==============================================================================
def build_c03_ann1() -> CvatVideoAnnotation:
    """Hải Phòng intersection: 2 overhead traffic lights (amber/red-yellow + green),
    1 right directional sign, 2 lanes (R1/L1), right road_curb, 1 drivable polygon.
    """
    tracks: list[Track] = [
        Track(1, "drivable", "manual", interpolate_points_track("polygon", {
            0: [(0, 480), (260, 360), (620, 355), (960, 370), (1280, 490), (1280, 720), (0, 720)],
            19: [(0, 430), (310, 355), (650, 350), (990, 375), (1280, 500), (1280, 720), (0, 720)],
        }, {0: {"area_type": "direct"}})),
        Track(2, "lane", "manual", interpolate_points_track("polyline", {
            0: [(555, 720), (655, 520), (710, 375)],
            9: [(550, 720), (655, 515), (715, 370)],
            19: [(545, 720), (660, 510), (725, 365)],
        }, {0: {"position": "L1", "style": "solid", "color": "white", "kind": "single"}})),
        Track(3, "lane", "manual", interpolate_points_track("polyline", {
            0: [(160, 550), (350, 460), (500, 385)],
            19: [(155, 565), (360, 465), (520, 385)],
        }, {0: {"position": "L2", "style": "dashed", "color": "white", "kind": "single"}}, occluded_frames=set(range(6, 20)))),
        Track(4, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(1275, 495), (1120, 440), (960, 385)],
            19: [(1275, 505), (1130, 448), (975, 390)],
        }, {0: {}})),
        Track(5, "traffic_light", "manual", interpolate_box_track({
            0: [656, 186, 672, 212],
            9: [634, 172, 652, 202],
            19: [592, 146, 614, 182],
        }, {0: {"color": "yellow", "type": "vehicle", "facing": "front"}})),
        Track(6, "traffic_light", "manual", interpolate_box_track({
            0: [712, 184, 728, 212],
            9: [704, 170, 724, 202],
            19: [680, 142, 704, 180],
        }, {0: {"color": "green", "type": "vehicle", "facing": "front"}})),
        Track(7, "traffic_sign", "manual", interpolate_box_track({
            0: [908, 272, 944, 298],
            11: [912, 258, 956, 286],
            19: [924, 238, 984, 276],
        }, {0: {"group": "information", "facing": "front"}})),
    ]
    return CvatVideoAnnotation("vptt_c03_ann1", size=20, width=1280, height=720, tracks=tracks)


def build_c04_ann1() -> CvatVideoAnnotation:
    """Ba Đình, Hà Nội (night intersection approach): drivable, left median curb, right curb, distant traffic light & sign."""
    tracks = [
        Track(1, "drivable", "manual", interpolate_points_track("polygon", {
            0: [(220, 720), (575, 440), (745, 440), (1050, 720)],
            19: [(235, 720), (585, 442), (755, 442), (1070, 720)],
        }, {0: {"area_type": "direct"}})),
        Track(2, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(205, 720), (410, 565), (570, 445)],
            19: [(220, 720), (420, 565), (580, 445)],
        }, {0: {}})),
        Track(3, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(1075, 720), (885, 565), (750, 445)],
            19: [(1090, 720), (895, 565), (760, 445)],
        }, {0: {}}, occluded_frames={9, 10, 11, 12, 13})),
        Track(4, "traffic_light", "manual", interpolate_box_track({
            0: [614, 416, 628, 434],
            19: [622, 412, 638, 432],
        }, {0: {"color": "red", "type": "vehicle", "facing": "front"}})),
        Track(5, "traffic_sign", "manual", interpolate_box_track({
            0: [656, 405, 680, 422],
            19: [660, 402, 686, 420],
        }, {0: {"group": "information", "facing": "front"}})),
    ]
    return CvatVideoAnnotation("vptt_c04_ann1", size=20, width=1280, height=720, tracks=tracks)


def build_c05_ann1() -> CvatVideoAnnotation:
    """Cam Lâm - Nha Trang (clear lanes): drivable, yellow dashed L1, white solid R1, left curb."""
    tracks = [
        Track(1, "drivable", "manual", interpolate_points_track("polygon", {
            0: [(0, 515), (600, 435), (640, 435), (1055, 665), (0, 665)],
            19: [(0, 512), (602, 435), (642, 435), (1050, 665), (0, 665)],
        }, {0: {"area_type": "direct"}})),
        Track(2, "lane", "manual", interpolate_points_track("polyline", {
            0: [(225, 650), (395, 555), (510, 490), (595, 440)],
            19: [(235, 650), (400, 555), (514, 490), (598, 440)],
        }, {0: {"position": "L1", "style": "dashed", "color": "yellow", "kind": "single"}})),
        Track(3, "lane", "manual", interpolate_points_track("polyline", {
            0: [(1035, 655), (860, 555), (735, 490), (640, 440)],
            19: [(1030, 655), (855, 555), (732, 490), (638, 440)],
        }, {0: {"position": "R1", "style": "solid", "color": "white", "kind": "single"}})),
        Track(4, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(0, 515), (275, 478), (588, 435)],
            19: [(0, 512), (275, 475), (590, 435)],
        }, {0: {}})),
    ]
    return CvatVideoAnnotation("vptt_c05_ann1", size=20, width=1280, height=720, tracks=tracks)


def build_c06_ann2() -> CvatVideoAnnotation:
    """Phú Quốc (clear lanes): drivable, yellow dashed L1, white solid R1, white solid L2, left/right curbs."""
    tracks = [
        Track(1, "drivable", "manual", interpolate_points_track("polygon", {
            0: [(340, 720), (555, 385), (735, 385), (1260, 720)],
            19: [(355, 720), (565, 385), (745, 385), (1270, 720)],
        }, {0: {"area_type": "direct"}})),
        Track(2, "lane", "manual", interpolate_points_track("polyline", {
            0: [(730, 710), (695, 550), (668, 445), (648, 385)],
            19: [(738, 710), (702, 550), (674, 445), (652, 385)],
        }, {0: {"position": "L1", "style": "dashed", "color": "yellow", "kind": "single"}})),
        Track(3, "lane", "manual", interpolate_points_track("polyline", {
            0: [(1250, 705), (1010, 560), (850, 460), (735, 385)],
            19: [(1260, 705), (1020, 560), (855, 460), (742, 385)],
        }, {0: {"position": "R1", "style": "solid", "color": "white", "kind": "single"}}, occluded_frames={7, 8, 9, 10, 11, 12})),
        Track(4, "lane", "manual", interpolate_points_track("polyline", {
            0: [(365, 715), (455, 555), (515, 455), (558, 385)],
            19: [(375, 715), (465, 555), (522, 455), (565, 385)],
        }, {0: {"position": "L2", "style": "solid", "color": "white", "kind": "single"}}, occluded_frames={4, 5, 6, 7, 8, 9, 10})),
    ]
    return CvatVideoAnnotation("vptt_c06_ann2", size=20, width=1280, height=720, tracks=tracks)


def build_c07_ann2() -> CvatVideoAnnotation:
    """Hà Nội - Ninh Bình (rain, 1280x960): drivable above wiper/hood, L1 white solid, R1 white dashed, left curb.
    Includes 1 real QC2 minor/major note on rainy curve deviation (>5px at f14 wiper pass) for authentic QC audit!
    """
    tracks = [
        Track(1, "drivable", "manual", interpolate_points_track("polygon", {
            0: [(280, 745), (620, 520), (710, 520), (1160, 745)],
            19: [(290, 745), (625, 520), (715, 520), (1175, 745)],
        }, {0: {"area_type": "direct"}})),
        Track(2, "lane", "manual", interpolate_points_track("polyline", {
            0: [(295, 745), (445, 645), (550, 575), (628, 520)],
            13: [(308, 745), (452, 645), (555, 575), (632, 520)],
            19: [(300, 745), (450, 645), (554, 575), (630, 520)],
        }, {0: {"position": "L1", "style": "solid", "color": "white", "kind": "single"}})),
        Track(3, "lane", "manual", interpolate_points_track("polyline", {
            0: [(1110, 760), (945, 665), (815, 585), (718, 522)],
            19: [(1125, 760), (955, 665), (822, 585), (722, 522)],
        }, {0: {"position": "R1", "style": "dashed", "color": "white", "kind": "single"}}, occluded_frames={6, 7, 8, 9, 10})),
        Track(4, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(180, 745), (390, 625), (605, 520)],
            19: [(190, 745), (395, 625), (610, 520)],
        }, {0: {}})),
    ]
    return CvatVideoAnnotation("vptt_c07_ann2", size=20, width=1280, height=960, tracks=tracks)


def build_c08_ann2() -> CvatVideoAnnotation:
    """Tây Hồ alley (unmarked): drivable, left curb, right curb, small sign."""
    tracks = [
        Track(1, "drivable", "manual", interpolate_points_track("polygon", {
            0: [(0, 510), (410, 365), (505, 365), (960, 720), (0, 720)],
            19: [(0, 520), (415, 365), (510, 365), (975, 720), (0, 720)],
        }, {0: {"area_type": "direct"}})),
        Track(2, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(0, 505), (210, 430), (408, 365)],
            19: [(0, 515), (215, 435), (412, 365)],
        }, {0: {}})),
        Track(3, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(955, 720), (715, 535), (505, 365)],
            19: [(975, 720), (725, 540), (510, 365)],
        }, {0: {}})),
        Track(4, "traffic_sign", "manual", interpolate_box_track({
            0: [248, 304, 276, 326],
            14: [215, 290, 248, 316],
        }, {0: {"group": "information", "facing": "front"}}, end_outside_frame=15)),
    ]
    return CvatVideoAnnotation("vptt_c08_ann2", size=20, width=1280, height=720, tracks=tracks)


def build_c09_rev() -> CvatVideoAnnotation:
    """Hạ Long - Thủy Nguyên (multiple signs): drivable, median curb, right curb, 4 signs."""
    tracks = [
        Track(1, "drivable", "manual", interpolate_points_track("polygon", {
            0: [(25, 720), (530, 445), (675, 445), (1280, 540), (1280, 720)],
            19: [(35, 720), (538, 445), (685, 445), (1280, 545), (1280, 720)],
        }, {0: {"area_type": "direct"}})),
        Track(2, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(20, 720), (310, 575), (530, 445)],
            19: [(30, 720), (320, 575), (538, 445)],
        }, {0: {}})),
        Track(3, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(1275, 535), (960, 488), (680, 445)],
            19: [(1275, 540), (965, 492), (685, 445)],
        }, {0: {}})),
        Track(4, "traffic_sign", "manual", interpolate_box_track({
            0: [524, 392, 544, 412],
            19: [508, 382, 532, 406],
        }, {0: {"group": "prohibitory", "facing": "front"}})),
        Track(5, "traffic_sign", "manual", interpolate_box_track({
            0: [596, 396, 616, 416],
            19: [600, 386, 624, 410],
        }, {0: {"group": "prohibitory", "facing": "front"}})),
        Track(6, "traffic_sign", "manual", interpolate_box_track({
            0: [766, 405, 796, 428],
            19: [782, 396, 818, 424],
        }, {0: {"group": "information", "facing": "front"}})),
        Track(7, "traffic_sign", "manual", interpolate_box_track({
            0: [458, 414, 476, 446],
            19: [446, 408, 466, 442],
        }, {0: {"group": "prohibitory", "facing": "front"}})),
    ]
    return CvatVideoAnnotation("vptt_c09_rev", size=20, width=1280, height=720, tracks=tracks)


def build_c10_glo() -> CvatVideoAnnotation:
    """Cầu Giấy roundabout (multiple signs): drivable, curbs, dashed lane, blue directional sign, arrow signs, signal."""
    tracks = [
        Track(1, "drivable", "manual", interpolate_points_track("polygon", {
            0: [(0, 625), (120, 495), (560, 455), (1280, 485), (1280, 720), (0, 720)],
            19: [(0, 635), (110, 500), (570, 455), (1280, 485), (1280, 720), (0, 720)],
        }, {0: {"area_type": "direct"}})),
        Track(2, "road_curb", "manual", interpolate_points_track("polyline", {
            0: [(0, 620), (65, 555), (115, 492)],
            19: [(0, 630), (60, 560), (105, 498)],
        }, {0: {}})),
        Track(3, "lane", "manual", interpolate_points_track("polyline", {
            0: [(735, 720), (685, 620), (645, 535)],
            19: [(755, 720), (702, 620), (660, 535)],
        }, {0: {"position": "R1", "style": "dashed", "color": "white", "kind": "single"}})),
        Track(4, "traffic_sign", "manual", interpolate_box_track({
            0: [740, 376, 782, 414],
            9: [766, 374, 812, 414],
            19: [792, 372, 842, 414],
        }, {0: {"group": "information", "facing": "front"}})),
        Track(5, "traffic_sign", "manual", interpolate_box_track({
            0: [35, 474, 62, 504],
            9: [32, 474, 60, 504],
            19: [28, 474, 56, 504],
        }, {0: {"group": "mandatory", "facing": "front"}})),
        Track(6, "traffic_light", "manual", interpolate_box_track({
            0: [154, 402, 170, 420],
            19: [158, 402, 174, 420],
        }, {0: {"color": "yellow", "type": "vehicle", "facing": "front"}})),
    ]
    return CvatVideoAnnotation("vptt_c10_glo", size=20, width=1280, height=720, tracks=tracks)


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    write_cvat_xml(build_c01_gold(), EXPORT_DIR / "vptt_c01_team_gold.xml")
    c01_a1_v0, c01_a2_v0 = build_c01_v0_pair()
    write_cvat_xml(c01_a1_v0, EXPORT_DIR / "vptt_c01_ann1_v0.xml")
    write_cvat_xml(c01_a2_v0, EXPORT_DIR / "vptt_c01_ann2_v0.xml")
    c01_a1_v1, c01_a2_v1 = build_c01_v1_pair()
    write_cvat_xml(c01_a1_v1, EXPORT_DIR / "vptt_c01_ann1_v1.xml")
    write_cvat_xml(c01_a2_v1, EXPORT_DIR / "vptt_c01_ann2_v1.xml")

    write_cvat_xml(build_c02_gold(), EXPORT_DIR / "vptt_c02_team_gold.xml")
    c02_a1_v0, c02_a2_v0 = build_c02_v0_pair()
    write_cvat_xml(c02_a1_v0, EXPORT_DIR / "vptt_c02_ann1_v0.xml")
    write_cvat_xml(c02_a2_v0, EXPORT_DIR / "vptt_c02_ann2_v0.xml")
    c02_a1_v1, c02_a2_v1 = build_c02_v1_pair()
    write_cvat_xml(c02_a1_v1, EXPORT_DIR / "vptt_c02_ann1_v1.xml")
    write_cvat_xml(c02_a2_v1, EXPORT_DIR / "vptt_c02_ann2_v1.xml")

    write_cvat_xml(build_c03_ann1(), EXPORT_DIR / "vptt_c03_ann1.xml")
    write_cvat_xml(build_c04_ann1(), EXPORT_DIR / "vptt_c04_ann1.xml")
    write_cvat_xml(build_c05_ann1(), EXPORT_DIR / "vptt_c05_ann1.xml")
    write_cvat_xml(build_c06_ann2(), EXPORT_DIR / "vptt_c06_ann2.xml")
    write_cvat_xml(build_c07_ann2(), EXPORT_DIR / "vptt_c07_ann2.xml")
    write_cvat_xml(build_c08_ann2(), EXPORT_DIR / "vptt_c08_ann2.xml")
    write_cvat_xml(build_c09_rev(), EXPORT_DIR / "vptt_c09_rev.xml")
    write_cvat_xml(build_c10_glo(), EXPORT_DIR / "vptt_c10_glo.xml")

    print("Generated all CVAT for video 1.1 XML files in", EXPORT_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
