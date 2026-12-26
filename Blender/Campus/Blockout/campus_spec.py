"""Authoritative metric specification for HCMUS Nguyen Van Cu campus miniature.

Pure Python (stdlib-only) single source of truth shared by:
- ``build_campus.py`` (deterministic Blender 5.3 scene builder & renderer)
- ``campus_mcp_server.py`` (local read-only stdio MCP inspection utility)
- ``tests/`` (portable geometry, adjacency, and camera-framing checks)

Coordinate system (1 Blender Unit = 1.0 metre; axes are diagram conventions from
``Sơ đồ trường.jpg``, NOT surveyed compass bearings):
- Origin ``(0, 0, 0)`` sits near the front-campus threshold on the diagram center.
- ``+X`` = Diagram Right (GĐ1, Văn phòng thông tin, Cổng vào bãi giữ xe, Trung tâm Tin học)
- ``-X`` = Diagram Left (Tòa nhà I, khu ATM / lối phụ bên trái, Dãy C và Dãy H)
- ``+Y`` = Diagram Rear / Top (Dãy F trải dài sau H/C/B/A/E và GĐ2 ở góc hậu-trái)
- ``-Y`` = Diagram Front / Bottom (Đường Nguyễn Văn Cừ và Cổng chính 227)
- ``+Z`` = Up (cao độ sân trường Z = 0.0 m)

User ground-truth override (supersedes older ``Sơ đồ trường.jpg``):
- Front-left block ``Căng tin`` from the older diagram is removed; its vacated plot
  south of Building ``H`` remains open paved/landscaped space with no invented building.
- Left-edge buildings ``C`` and ``H`` and rear-left Lecture Hall 2 (``GD2`` + covered
  connector to ``F``) are confirmed present and retained.
- Active campus building count = 11 (``I, GD1, INFO, IT, F, GD2, B, C, A, E, H``).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any


CAMPUS_META: dict[str, Any] = {
    "name_vi": "Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM — Cơ sở Nguyễn Văn Cừ",
    "name_en": "VNU-HCM University of Science — Nguyen Van Cu Campus",
    "address": "227 Nguyễn Văn Cừ, Phường 4, Quận 5, TP. Hồ Chí Minh",
    "units": "metres (1.0 BU = 1.0 m)",
    "axes_note": (
        "Các trục +/-X và +/-Y là quy ước theo sơ đồ mặt bằng (Sơ đồ trường.jpg), "
        "không phải phương vị la bàn đo đạc trắc địa."
    ),
    "user_layout_override": (
        "Cập nhật trực tiếp từ người dùng (thay thế sơ đồ cũ): loại bỏ khối Căng tin ở phía trước "
        "dãy H (để trống làm sân lát gạch và mảng cây xanh mở); giữ nguyên dãy C, dãy H ở biên trái "
        "và xác nhận GĐ2 (cùng lối nối có mái che sang dãy F) vẫn tồn tại ở góc hậu-trái (tổng 11 công trình)."
    ),
    "axes": {
        "+X": "Phía phải sơ đồ (GĐ1, Văn phòng thông tin, Cổng vào bãi giữ xe, Trung tâm Tin học)",
        "-X": "Phía trái sơ đồ (Tòa nhà I, khu ATM / lối phụ trái, Dãy C, Dãy H và GĐ2)",
        "+Y": "Phía hậu / trên sơ đồ (Dãy F trải dài sau H/C/B/A/E và GĐ2 ở góc hậu-trái)",
        "-Y": "Mặt tiền / dưới sơ đồ (Đường Nguyễn Văn Cừ, Cổng chính 227)",
        "+Z": "Chiều cao tính từ cao độ sân trường Z = 0.0 m",
    },
    "scale_calibration": {
        "anchor_method": (
            "Hiệu chuẩn ước lượng từ chiều cao tầng chuẩn giảng đường đại học Việt Nam "
            "(~3.6 m/tầng cho dãy 5 tầng B/C/E/F ≈ 18.5 m; dãy A 3 tầng kiểu Đông Dương ~4.0 m/tầng "
            "+ mái dốc nông sẫm màu ≈ 13.85 m; Tòa nhà I 11 tầng ≈ 39.5 m) đối chiếu tỷ lệ mặt bằng trên "
            "Sơ đồ trường.jpg, cập nhật thực địa từ người dùng và góc chụp thực tế."
        ),
        "estimated_site_width_m": 132.0,
        "estimated_site_depth_m": 102.0,
        "street_front_y_m": -43.0,
        "rear_limit_y_m": 59.0,
        "status": "estimated_from_survey_and_storey_calibration",
    },
}


# Full ground presentation plinth bounds (used to ensure cameras never clip front/rear corners)
SITE_BASE_BOUNDS: dict[str, float] = {
    "x0": -76.0,
    "x1": 78.0,
    "y0": -60.0,
    "y1": 63.0,
}


@dataclass(frozen=True)
class BuildingSpec:
    id: str
    object_name: str
    collection: str
    name_vi: str
    name_en: str
    zone: str
    x0: float
    y0: float
    x1: float
    y1: float
    height: float
    storeys: int
    roof_type: str
    architectural_style: str
    facade_cues: tuple[str, ...]
    evidence_level: str  # verified_photo | verified_video | map_derived
    references: tuple[str, ...]
    notes: str = ""

    @property
    def width(self) -> float:
        return round(self.x1 - self.x0, 3)

    @property
    def depth(self) -> float:
        return round(self.y1 - self.y0, 3)

    @property
    def center(self) -> tuple[float, float, float]:
        return (
            round((self.x0 + self.x1) * 0.5, 3),
            round((self.y0 + self.y1) * 0.5, 3),
            round(self.height * 0.5, 3),
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["width_m"] = self.width
        data["depth_m"] = self.depth
        data["center_m"] = list(self.center)
        return data


@dataclass(frozen=True)
class GateSpec:
    id: str
    name_vi: str
    x_center: float
    y_line: float
    width: float
    height: float
    sign_text: str
    features: tuple[str, ...]
    references: tuple[str, ...]


@dataclass(frozen=True)
class CourtyardSpec:
    id: str
    name_vi: str
    x0: float
    y0: float
    x1: float
    y1: float
    surface: str
    character: str
    references: tuple[str, ...]


@dataclass(frozen=True)
class RouteSpec:
    id: str
    name_vi: str
    kind: str  # street | vehicle_drive | pedestrian_walkway | courtyard_axis
    x0: float
    y0: float
    x1: float
    y1: float
    description: str


@dataclass(frozen=True)
class TreeSpec:
    id: str
    group: str
    x: float
    y: float
    height: float
    canopy_radius: float
    style: str  # shade_plaza | rain_tree | alley_ancient | courtyard_shade | street_tree
    seed: int


@dataclass(frozen=True)
class BenchSpec:
    id: str
    zone: str
    x: float
    y: float
    yaw_deg: float


@dataclass(frozen=True)
class CameraSpec:
    name: str
    purpose: str
    camera_type: str  # PERSP | ORTHO
    location: tuple[float, float, float]
    target: tuple[float, float, float]
    lens_mm: float = 31.0
    ortho_scale: float = 242.0
    render_ortho_scale: float | None = None
    render_width: int = 1920
    render_height: int = 1080
    output_filename: str | None = None


# Active 11 campus buildings (CANTEEN removed per user update; GD2, C, H confirmed retained)
BUILDINGS: tuple[BuildingSpec, ...] = (
    BuildingSpec(
        id="I",
        object_name="Building_I",
        collection="01_Buildings_Front",
        name_vi="Tòa nhà I",
        name_en="Building I",
        zone="front_left",
        x0=-46.0,
        y0=-36.0,
        x1=-8.0,
        y1=-19.0,
        height=39.5,
        storeys=11,
        roof_type="flat_parapet_penthouse",
        architectural_style="Tòa nhà cao tầng hiện đại (điểm nhấn mặt tiền trái)",
        facade_cues=(
            "11 tầng cao nổi bật màu kem-be với các băng cửa kính ngang liên tục và ô văng che nắng",
            "Cổng sảnh chính thông tầng với hệ cột lớn màu đỏ cam/gạch và mái sảnh đua rộng màu đỏ cam",
            "Băng lam ô quả trám (diamond lattice) màu trắng chạy ngang dưới mái sảnh giữa các cột lớn (khớp vid6.jpg)",
            "Bậc tam cấp đá rộng với tay vịn dẫn lên sảnh chính",
            "Mảng tường nhấn dọc màu đỏ cam hai bên hông và mặt sau nhìn ra hẻm dãy C",
        ),
        evidence_level="verified_video",
        references=(
            "Sơ đồ trường.jpg",
            "CampusTools/review/video.jpg",
            "CampusTools/review/vid1.jpg",
            "CampusTools/review/vid2.jpg",
            "CampusTools/review/vid3.jpg",
            "CampusTools/review/vid4.jpg",
            "CampusTools/review/vid5.jpg",
            "CampusTools/review/vid6.jpg",
            "IMG_7877.HEIC",
            "IMG_7895.HEIC",
        ),
    ),
    BuildingSpec(
        id="GD1",
        object_name="Building_GD1",
        collection="01_Buildings_Front",
        name_vi="Giảng đường 1 (GĐ1)",
        name_en="Lecture Hall 1 (GD1)",
        zone="front_right",
        x0=20.0,
        y0=-30.0,
        x1=36.5,
        y1=-14.0,
        height=10.8,
        storeys=2,
        roof_type="flat_parapet",
        architectural_style="Giảng đường khối hiện đại với hệ lam đứng đặc trưng",
        facade_cues=(
            "Tường màu kem sáng 2 tầng với nhịp lam chắn nắng đứng màu đỏ gạch nổi khối ở tầng trên và các mặt bên",
            "Lối vào mặt trái (-X) phẳng ngang cao độ sân (không bậc tam cấp), khoảng tiếp cận thông thoáng (khớp vid5.jpg)",
            "Hai cửa lớn khung gỗ đậm cánh kính tối màu đặt song song ở tầng trệt dưới mái đón ngang thanh mảnh có cột mảnh đỡ",
            "Ô cửa sổ chớp tối màu tầng trên cân đối hai bên mảng tường kem",
        ),
        evidence_level="verified_video",
        references=(
            "Sơ đồ trường.jpg",
            "CampusTools/review/video.jpg",
            "CampusTools/review/vid0.jpg",
            "CampusTools/review/vid4.jpg",
            "CampusTools/review/vid5.jpg",
            "CampusTools/review/vid6.jpg",
            "CampusTools/review/vid7.jpg",
            "20261225_165704.mp4 (00:04)",
        ),
    ),
    BuildingSpec(
        id="INFO",
        object_name="Building_InfoOffice",
        collection="01_Buildings_Front",
        name_vi="Văn phòng thông tin",
        name_en="Information Office",
        zone="front_right",
        x0=37.5,
        y0=-38.5,
        x1=45.0,
        y1=-30.5,
        height=7.4,
        storeys=2,
        roof_type="flat_parapet",
        architectural_style="Khối dịch vụ sinh viên thấp tầng mặt tiền phải",
        facade_cues=(
            "Khối 2 tầng màu kem trắng nhỏ gọn cạnh GĐ1, phía trái lối vào Cổng bãi giữ xe (+X)",
            "Mặt kính tầng trệt, mái sảnh điểm viền xanh HCMUS và bậc thềm vào cửa",
        ),
        evidence_level="map_derived",
        references=("Sơ đồ trường.jpg", "CampusTools/review/vid6.jpg"),
        notes="Chưa có ảnh cận mặt đứng riêng; kích thước và bố trí suy ra từ Sơ đồ trường.jpg.",
    ),
    BuildingSpec(
        id="IT",
        object_name="Building_ITCenter",
        collection="01_Buildings_Front",
        name_vi="Trung tâm Tin học",
        name_en="IT Center",
        zone="far_right",
        x0=54.5,
        y0=-36.0,
        x1=69.0,
        y1=-6.0,
        height=21.5,
        storeys=6,
        roof_type="flat_parapet_penthouse",
        architectural_style="Khối văn phòng-đào tạo hiện đại phía phải (+X)",
        facade_cues=(
            "Khối 6 tầng vươn dọc biên phải giáp đường Nguyễn Văn Cừ và đường vào bãi giữ xe (+X)",
            "Tường sáng hiện đại kết hợp mảng kính xanh xám lớn và trụ đứng phân nhịp",
            "Mái đón sảnh tầng trệt quay ra lối vào mặt tiền phía trước",
        ),
        evidence_level="map_derived",
        references=("Sơ đồ trường.jpg",),
        notes="Thiếu góc chụp ngoại thất cận cảnh trong bộ ảnh/video hiện tại; dựng khối theo sơ đồ và ngữ cảnh biên phải.",
    ),
    BuildingSpec(
        id="F",
        object_name="Building_F",
        collection="02_Buildings_Core",
        name_vi="Dãy F",
        name_en="Building F",
        zone="rear_spine",
        x0=-63.0,
        y0=36.0,
        x1=45.0,
        y1=47.0,
        height=18.5,
        storeys=5,
        roof_type="flat_parapet",
        architectural_style="Dãy học thuật 5 tầng trải dài mặt hậu nối liền H/C/B/A/E",
        facade_cues=(
            "Trải dài toàn bộ phía hậu (+Y) nối liền từ dãy H, C, B, A đến dãy E",
            "Hành lang mở 5 tầng màu kem với lan can tường đặc và hệ cột vuông đều nhịp",
            "Khối sảnh cầu thang trung tâm nhô nhẹ thẳng trục sân B-A, gắn chữ F đỏ",
            "Mái đón sảnh màu đỏ đô nổi dòng chữ TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN",
        ),
        evidence_level="verified_photo",
        references=(
            "Sơ đồ trường.jpg",
            "IMG_7890.HEIC",
            "IMG_7891.HEIC",
            "IMG_7892.HEIC",
            "IMG_7893.HEIC",
            "IMG_7898.HEIC",
        ),
    ),
    BuildingSpec(
        id="GD2",
        object_name="Building_GD2",
        collection="02_Buildings_Core",
        name_vi="Giảng đường 2 (GĐ2)",
        name_en="Lecture Hall 2 (GD2)",
        zone="rear_left",
        x0=-63.0,
        y0=49.0,
        x1=-43.0,
        y1=59.0,
        height=11.2,
        storeys=2,
        roof_type="stepped_auditorium",
        architectural_style="Khối giảng đường lớn góc hậu-trái sau dãy H và đầu trái dãy F",
        facade_cues=(
            "Khối giảng đường 2 tầng cao thoáng, mái giật cấp lấy sáng và nhịp lam đứng chắn nắng",
            "Nối với mặt hậu dãy F qua lối đi có mái che ngắn (xác nhận thực địa vẫn còn GĐ2)",
        ),
        evidence_level="map_derived",
        references=("Sơ đồ trường.jpg",),
        notes="Người dùng xác nhận GĐ2 vẫn tồn tại sau dãy H/F; chưa có ảnh chụp cận mặt đứng riêng.",
    ),
    BuildingSpec(
        id="B",
        object_name="Building_B",
        collection="02_Buildings_Core",
        name_vi="Dãy B",
        name_en="Building B",
        zone="core_middle",
        x0=-16.0,
        y0=-11.0,
        x1=-5.0,
        y1=36.0,
        height=18.5,
        storeys=5,
        roof_type="flat_parapet",
        architectural_style="Dãy phòng học 5 tầng hành lang mở hướng sân trung tâm",
        facade_cues=(
            "5 tầng sơn màu kem be ấm, hành lang ngoài dài mở về phía phải (+X) nhìn ra sân B-A",
            "Chữ B màu đỏ gắn nổi trên mảng tường góc trước-phải và giữa sân",
            "Dãy cờ đỏ nhỏ treo dọc lan can các tầng trên",
            "Đầu trước (-Y) là lõi thang và mảng tường đặc tiếp giáp lối vào mái vòm C-B",
        ),
        evidence_level="verified_photo",
        references=(
            "Sơ đồ trường.jpg",
            "IMG_7875.HEIC",
            "IMG_7876.HEIC",
            "IMG_7883.HEIC",
            "IMG_7887.HEIC",
            "IMG_7888.HEIC",
            "CampusTools/review/vid8.jpg",
        ),
    ),
    BuildingSpec(
        id="C",
        object_name="Building_C",
        collection="02_Buildings_Core",
        name_vi="Dãy C",
        name_en="Building C",
        zone="core_middle",
        x0=-36.0,
        y0=-11.0,
        x1=-25.0,
        y1=36.0,
        height=18.5,
        storeys=5,
        roof_type="flat_parapet",
        architectural_style="Dãy phòng học 5 tầng song song dãy B, nối mái vòm C-B",
        facade_cues=(
            "5 tầng đồng bộ màu kem be với dãy B, nằm trực diện phía sau Tòa nhà I",
            "Hành lang mở 5 tầng ở mặt phải (+X) quay trực tiếp vào mái vòm C–B (IMG_7879, IMG_7895, vid10)",
            "Dải kính cầu thang đứng khung màu đồng chạy suốt 5 tầng ở đầu mặt trước (-Y) kèm chữ C đỏ",
            "Mặt trái (-X) quay ra sân mở dãy C–H với băng cửa sổ thụt sâu và ô văng che nắng đều tầng",
        ),
        evidence_level="verified_photo",
        references=(
            "Sơ đồ trường.jpg",
            "IMG_7877.HEIC",
            "IMG_7878.HEIC",
            "IMG_7879.HEIC",
            "IMG_7880.HEIC",
            "IMG_7882.HEIC",
            "CampusTools/review/vid10.jpg",
        ),
    ),
    BuildingSpec(
        id="A",
        object_name="Building_A",
        collection="02_Buildings_Core",
        name_vi="Dãy A",
        name_en="Building A",
        zone="core_middle",
        x0=15.0,
        y0=-9.0,
        x1=26.0,
        y1=33.5,
        height=13.85,
        storeys=3,
        roof_type="shallow_dark_hip_with_red_awnings",
        architectural_style="Kiến trúc Đông Dương cổ điển 3 tầng mái trên dốc nông sẫm màu kèm mái hiên ngói đỏ",
        facade_cues=(
            "3 tầng tường vàng kem ấm, mái chính trên cùng dốc nông sẫm màu (IMG_7886, IMG_7889)",
            "Mái hiên đua sâu có hệ console/kèo gỗ tam giác sơn kem nâng đỡ",
            "Mái ngói đỏ đất nung hiên tầng trệt chạy liên tục trên hàng cột vuông kèm chóp mái nhỏ trên cửa",
            "Đai mái ngói đỏ mỏng phân tầng lầu 2 và cửa chớp gỗ lá sách tối màu",
            "Chữ A đỏ nổi ở đầu hồi trước (-Y) và mặt trái (-X) hướng sân trung tâm",
        ),
        evidence_level="verified_photo",
        references=(
            "Sơ đồ trường.jpg",
            "IMG_7875.HEIC",
            "IMG_7884.HEIC",
            "IMG_7886.HEIC",
            "IMG_7889.HEIC",
            "IMG_7890.HEIC",
            "IMG_7893.HEIC",
            "IMG_7899.HEIC",
            "CampusTools/review/vid7.jpg",
        ),
    ),
    BuildingSpec(
        id="E",
        object_name="Building_E",
        collection="02_Buildings_Core",
        name_vi="Dãy E",
        name_en="Building E",
        zone="core_middle",
        x0=34.0,
        y0=-9.0,
        x1=45.0,
        y1=36.0,
        height=18.5,
        storeys=5,
        roof_type="flat_parapet",
        architectural_style="Dãy phòng học-hành chính 5 tầng phía phải dãy A",
        facade_cues=(
            "5 tầng màu kem với ban công hành lang đua gọn và cột biên",
            "Chữ E đỏ gắn nổi trên góc sảnh trước-trái đối diện đầu trước dãy A",
            "Lõi cầu thang vách kính đứng khung tối quay về hẻm cây cổ thụ A-E",
            "Bậc tam cấp lát gạch đỏ ở lối vào gần góc giáp dãy F",
        ),
        evidence_level="verified_photo",
        references=(
            "Sơ đồ trường.jpg",
            "IMG_7885.HEIC",
            "IMG_7886.HEIC",
            "IMG_7898.HEIC",
            "IMG_7901.HEIC",
            "IMG_7903.HEIC",
            "IMG_7904.HEIC",
        ),
    ),
    BuildingSpec(
        id="H",
        object_name="Building_H",
        collection="02_Buildings_Core",
        name_vi="Dãy H",
        name_en="Building H",
        zone="rear_left",
        x0=-63.0,
        y0=18.0,
        x1=-50.0,
        y1=36.0,
        height=15.5,
        storeys=4,
        roof_type="flat_parapet",
        architectural_style="Dãy học thuật 4 tầng biên trái nối vào đầu trái dãy F",
        facade_cues=(
            "Khối 4 tầng sơn kem hài hòa với dãy C/F, hành lang mở quay về sân trong dãy C",
            "Cửa sổ thụt sâu kèm ô văng ngang chắn nắng và cầu thang góc nối dãy F",
        ),
        evidence_level="map_derived",
        references=("Sơ đồ trường.jpg",),
        notes="Biên trái sau Tòa nhà I chỉ giữ dãy C và dãy H theo xác nhận thực địa của người dùng; mặt đứng suy ra từ ngữ cảnh dãy F.",
    ),
)

BUILDINGS_BY_ID: dict[str, BuildingSpec] = {b.id: b for b in BUILDINGS}


# Ribbed arched canopy spanning between Building C (x=-25) and Building B (x=-16)
CB_VAULT_CANOPY: dict[str, Any] = {
    "object_name": "Canopy_CB_Vault",
    "collection": "02_Buildings_Core",
    "name_vi": "Mái vòm C–B (Nhà xe CBNV & Khu tự học)",
    "x0": -25.0,
    "x1": -16.0,
    "y0": -10.5,
    "y1": 35.5,
    "spring_z": 16.2,
    "rise": 3.4,
    "portal_sign": "NHÀ XE CÁN BỘ NHÂN VIÊN",
    "references": ("Sơ đồ trường.jpg", "IMG_7879.HEIC", "IMG_7881.HEIC", "IMG_7895.HEIC", "IMG_7896.HEIC"),
}


GATE_LOGO_FILENAME: str = "hcmus-gate-logo.png"


# Gates aligned to Sơ đồ trường.jpg pixel cues + official gate-vietjack.png / hcmus-gate-logo.png:
# - Left side x≈106px -> ATM / side path (no verified parking label)
# - Center x≈275px -> Open-sky Main Gate 227 (clear X=0.8..9.2 centered at X=5.0)
# - Right side x≈410px -> CỔNG VÀO BÃI GIỮ XE between GD1/Info and IT Center (X = +50.0)
GATES: tuple[GateSpec, ...] = (
    GateSpec(
        id="GATE_MAIN",
        name_vi="Cổng chính 227 Nguyễn Văn Cừ",
        x_center=5.0,
        y_line=-43.0,
        width=8.4,
        height=4.15,
        sign_text="227 · HCMUS (hcmus-gate-logo.png)",
        features=(
            "Lối vào hở trời rộng 8.4 m (X=0.8..9.2, tâm X=5.0) thông thoáng tuyệt đối thẳng vạch sang đường và trục đi bộ chính (khớp vid0.jpg)",
            "Trụ cổng trắng bên trái (X=-1.2..0.8) gắn chữ số nổi 227; cánh cổng sắt tối màu mở rộng vào trong sát hai mép trụ",
            "Trụ trắng trung gian (X=9.2..10.5) và mảng tường xanh dương bên phải (X=10.8..16.8) gắn biểu trưng chính thức hcmus-gate-logo.png (206×65, chuyển đổi thành lưới phẳng trắng chuẩn tỷ lệ, khớp gate-vietjack.png)",
        ),
        references=(
            "Sơ đồ trường.jpg",
            "CampusTools/review/gate-vietjack.png",
            "Blender/Campus/Blockout/hcmus-gate-logo.png",
            "CampusTools/review/vid0.jpg",
            "20261225_165435.mp4 (00:04)",
        ),
    ),
    GateSpec(
        id="GATE_PARKING",
        name_vi="Cổng vào bãi giữ xe",
        x_center=50.0,
        y_line=-43.0,
        width=7.8,
        height=4.4,
        sign_text="CỔNG VÀO BÃI GIỮ XE",
        features=(
            "Nằm bên phải Cổng chính (+X, nhãn sơ đồ x≈410px), giữa cụm GĐ1/Văn phòng thông tin và Trung tâm Tin học",
            "Trụ cổng trắng, bảng hiệu xanh CỔNG VÀO BÃI GIỮ XE, barie kiểm soát xe và chốt bảo vệ",
            "Dẫn thẳng vào tuyến xe biên phải (+X) ngăn cách dãy E với Trung tâm Tin học",
        ),
        references=("Sơ đồ trường.jpg",),
    ),
    GateSpec(
        id="GATE_LEFT_ATM",
        name_vi="Khu ATM và lối phụ bên trái",
        x_center=-53.0,
        y_line=-43.0,
        width=5.4,
        height=3.6,
        sign_text="ATM",
        features=(
            "Nằm bên trái mặt tiền Nguyễn Văn Cừ (-X, vị trí sơ đồ x≈106px) sát hông trái Tòa nhà I",
            "Gồm buồng máy ATM nhỏ gọn và lối đi phụ dọc hông trái Tòa nhà I dẫn vào sân mở phía trái dãy C và dãy H",
        ),
        references=("Sơ đồ trường.jpg",),
    ),
)


COURTYARDS: tuple[CourtyardSpec, ...] = (
    CourtyardSpec(
        id="MAIN_PLAZA",
        name_vi="Sân trước & Hàng cây đôi",
        x0=-8.0,
        y0=-42.5,
        x1=19.5,
        y1=-11.0,
        surface="gạch lát sân xám sáng kết hợp bồn cây đá và lối xe nhựa",
        character="Không gian đón mở ngay sau Cổng 227 với hai hàng cây bóng mát cổ thụ và ghế đá trắng.",
        references=("Sơ đồ trường.jpg", "CampusTools/review/vid0.jpg", "CampusTools/review/vid2.jpg", "CampusTools/review/vid6.jpg"),
    ),
    CourtyardSpec(
        id="BA_COURTYARD",
        name_vi="Sân trung tâm giữa dãy B và dãy A",
        x0=-5.0,
        y0=-11.0,
        x1=15.0,
        y1=36.0,
        surface="sân nhựa/bê tông xám sẫm, thềm đá cột cờ đầu sân, viền hành lang gạch sáng và bồn gạch đỏ quanh gốc cây cổ thụ",
        character="Trục lõi lịch sử của cơ sở NVC nối bệ cột cờ đầu sân đến cây cổ thụ lớn trước mái đỏ đô dãy F.",
        references=("Sơ đồ trường.jpg", "IMG_7875.HEIC", "IMG_7887.HEIC", "IMG_7888.HEIC", "IMG_7890.HEIC", "IMG_7891.HEIC"),
    ),
    CourtyardSpec(
        id="CB_ATRIUM",
        name_vi="Khoảng sân có mái vòm giữa dãy C và dãy B",
        x0=-25.0,
        y0=-10.5,
        x1=-16.0,
        y1=35.5,
        surface="nền xi măng và gạch hành lang có mái vòm cao lấy sáng",
        character="Nhà xe cán bộ nhân viên ở đầu trước và dãy bàn gỗ tự học sinh viên phía sâu bên trong.",
        references=("Sơ đồ trường.jpg", "IMG_7879.HEIC", "IMG_7881.HEIC", "IMG_7895.HEIC", "IMG_7896.HEIC"),
    ),
    CourtyardSpec(
        id="INNER_C_COURTYARD",
        name_vi="Sân mở phía trái dãy C và dãy H",
        x0=-63.0,
        y0=-11.0,
        x1=-36.0,
        y1=36.0,
        surface="sân lát gạch xen thảm cây xanh, lối đi bộ và ghế đá (phần sân phía trước dãy H để mở theo xác nhận người dùng)",
        character="Không gian mở rợp bóng cây phía trái dãy C và trước dãy H, kết nối từ lối phụ bên trái Tòa nhà I lên hành lang dãy F.",
        references=("Sơ đồ trường.jpg", "IMG_7882.HEIC", "CampusTools/review/vid10.jpg"),
    ),
    CourtyardSpec(
        id="AE_ALLEY",
        name_vi="Hẻm cây cổ thụ giữa dãy A và dãy E",
        x0=26.0,
        y0=-9.0,
        x1=34.0,
        y1=36.0,
        surface="sân bê tông hẹp có bồn gạch đỏ ôm cây cổ thụ sát dãy F",
        character="Lối đi rợp bóng giữa dãy A mái trên sẫm màu + hiên đỏ và dãy E 5 tầng hiện đại.",
        references=("Sơ đồ trường.jpg", "IMG_7885.HEIC", "IMG_7898.HEIC", "IMG_7901.HEIC", "IMG_7903.HEIC"),
    ),
)


ROUTES: tuple[RouteSpec, ...] = (
    RouteSpec(
        id="STREET_NVC",
        name_vi="Đường Nguyễn Văn Cừ",
        kind="street",
        x0=-76.0,
        y0=-58.5,
        x1=78.0,
        y1=-48.0,
        description="Tuyến đường chính mặt tiền phía trước (-Y) với 2 chiều xe, vạch phân làn và vạch sang đường trước Cổng 227.",
    ),
    RouteSpec(
        id="SIDEWALK_NVC",
        name_vi="Vỉa hè Nguyễn Văn Cừ",
        kind="pedestrian_walkway",
        x0=-76.0,
        y0=-48.0,
        x1=78.0,
        y1=-43.0,
        description="Vỉa hè lát gạch dọc mặt tiền trường với hàng cây đường phố và đèn chiếu sáng.",
    ),
    RouteSpec(
        id="PROMENADE_MAIN",
        name_vi="Trục đi bộ chính Cổng 227 – Sân cờ B–A",
        kind="pedestrian_walkway",
        x0=1.0,
        y0=-43.0,
        x1=9.0,
        y1=-18.5,
        description="Tuyến đi bộ lát đá sáng xuyên giữa hai hàng cây bóng mát từ khoảng mở Cổng 227 tới đường ngang nội bộ và dẫn thẳng vào sân cờ đầu dãy B–A.",
    ),
    RouteSpec(
        id="WALKWAY_LEFT_ATM_SIDE",
        name_vi="Lối đi phụ bên trái (khu ATM – hông Tòa nhà I – sân mở dãy C/H)",
        kind="pedestrian_walkway",
        x0=-56.5,
        y0=-43.0,
        x1=-49.0,
        y1=-14.0,
        description="Lối tiếp cận phụ bên trái (-X) đi qua điểm ATM sát hông trái Tòa nhà I hướng tới sân mở và dãy H.",
    ),
    RouteSpec(
        id="DRIVE_RIGHT_PARKING",
        name_vi="Đường xe Cổng vào bãi giữ xe (biên phải +X giữa GĐ1/E và Trung tâm Tin học)",
        kind="vehicle_drive",
        x0=45.8,
        y0=-43.0,
        x1=54.0,
        y1=45.0,
        description="Tuyến xe chính đi từ Cổng vào bãi giữ xe (+X) giữa GĐ1/Văn phòng thông tin/dãy E và Trung tâm Tin học vào khu giữ xe nội bộ.",
    ),
    RouteSpec(
        id="SPINE_CROSS_CAMPUS",
        name_vi="Đường nội bộ ngang sau Tòa nhà I – trước B/A/E",
        kind="vehicle_drive",
        x0=-56.5,
        y0=-18.5,
        x1=45.8,
        y1=-11.2,
        description="Tuyến giao thông nội bộ kết nối ngang toàn trường từ biên trái qua hẻm sau Tòa nhà I, ngang trước sân B–A đến đường vào bãi giữ xe biên phải tại X=45.8.",
    ),
    RouteSpec(
        id="WALKWAY_INNER_C",
        name_vi="Lối đi bộ sân mở dãy C – dãy H",
        kind="pedestrian_walkway",
        x0=-45.5,
        y0=-11.5,
        x1=-40.5,
        y1=35.5,
        description="Đường dạo lát gạch rõ nét dọc sân mở giữa dãy H và mặt trái dãy C, thông từ hẻm Tòa nhà I đến hành lang dãy F.",
    ),
)


# Flagpole positioned just INSIDE the B–A courtyard mouth (clear of cross road Y=-18.5..-11.2)
FLAGPOLE_POS: tuple[float, float] = (5.0, -7.8)
FLAGPOLE_PEDESTAL_RADIUS: float = 2.85


TREE_SPECS: tuple[TreeSpec, ...] = (
    # Twin rows of mature shade trees framing the Main Gate -> Flagpole promenade
    TreeSpec("T_PLAZA_W1", "Trees_TwinRows_MainPlaza", -2.2, -37.0, 10.8, 4.1, "shade_plaza", 101),
    TreeSpec("T_PLAZA_W2", "Trees_TwinRows_MainPlaza", -2.2, -30.0, 11.6, 4.4, "shade_plaza", 102),
    TreeSpec("T_PLAZA_W3", "Trees_TwinRows_MainPlaza", -2.2, -23.0, 10.5, 4.0, "shade_plaza", 103),
    TreeSpec("T_PLAZA_W4", "Trees_TwinRows_MainPlaza", -2.2, -16.5, 9.8, 3.6, "shade_plaza", 104),
    TreeSpec("T_PLAZA_E1", "Trees_TwinRows_MainPlaza", 12.2, -37.0, 11.2, 4.2, "shade_plaza", 105),
    TreeSpec("T_PLAZA_E2", "Trees_TwinRows_MainPlaza", 12.2, -30.0, 12.0, 4.5, "shade_plaza", 106),
    TreeSpec("T_PLAZA_E3", "Trees_TwinRows_MainPlaza", 12.2, -23.0, 10.9, 4.1, "shade_plaza", 107),
    TreeSpec("T_PLAZA_E4", "Trees_TwinRows_MainPlaza", 12.2, -16.5, 10.0, 3.7, "shade_plaza", 108),
    # Iconic courtyard landmark trees + open landscaped left & rear buffer greenery
    TreeSpec("T_BA_GIANT_RAIN", "Trees_Courtyard_Landmarks", 4.6, 27.2, 16.5, 8.2, "rain_tree", 201),
    TreeSpec("T_AE_ANCIENT", "Trees_Courtyard_Landmarks", 30.0, 29.0, 15.8, 4.8, "alley_ancient", 202),
    TreeSpec("T_AE_SOUTH", "Trees_Courtyard_Landmarks", 30.2, 8.0, 10.5, 3.2, "courtyard_shade", 203),
    TreeSpec("T_INNER_C1", "Trees_Courtyard_Landmarks", -46.8, -4.0, 9.2, 3.3, "courtyard_shade", 204),
    TreeSpec("T_INNER_C2", "Trees_Courtyard_Landmarks", -39.2, 6.0, 10.2, 3.6, "courtyard_shade", 205),
    TreeSpec("T_INNER_C3", "Trees_Courtyard_Landmarks", -46.5, 16.0, 9.8, 3.5, "courtyard_shade", 206),
    TreeSpec("T_INNER_C4", "Trees_Courtyard_Landmarks", -39.5, 26.5, 10.6, 3.7, "courtyard_shade", 207),
    TreeSpec("T_LEFT_OPEN1", "Trees_Courtyard_Landmarks", -57.5, -5.0, 10.4, 3.9, "courtyard_shade", 215),
    TreeSpec("T_LEFT_OPEN2", "Trees_Courtyard_Landmarks", -57.5, 8.0, 11.0, 4.1, "courtyard_shade", 216),
    TreeSpec("T_GD1_GARDEN1", "Trees_Courtyard_Landmarks", 22.0, -37.2, 9.5, 3.5, "shade_plaza", 208),
    TreeSpec("T_GD1_GARDEN2", "Trees_Courtyard_Landmarks", 31.5, -37.2, 10.2, 3.7, "shade_plaza", 209),
    TreeSpec("T_I_LEFT_CORNER", "Trees_Courtyard_Landmarks", -62.5, -35.5, 10.0, 3.8, "shade_plaza", 210),
    TreeSpec("T_I_LEFT_MID", "Trees_Courtyard_Landmarks", -62.5, -24.5, 10.8, 3.9, "shade_plaza", 211),
    TreeSpec("T_REAR_LEFT", "Trees_Courtyard_Landmarks", -36.0, 53.0, 11.2, 4.4, "courtyard_shade", 212),
    TreeSpec("T_REAR_RIGHT1", "Trees_Courtyard_Landmarks", 58.0, 22.0, 10.5, 4.0, "courtyard_shade", 213),
    TreeSpec("T_REAR_RIGHT2", "Trees_Courtyard_Landmarks", 58.0, 38.0, 11.4, 4.3, "courtyard_shade", 214),
    # Street trees lining Nguyen Van Cu sidewalk
    TreeSpec("T_ST_1", "Trees_Street_and_Perimeter", -70.0, -46.2, 9.2, 3.4, "street_tree", 301),
    TreeSpec("T_ST_2", "Trees_Street_and_Perimeter", -61.0, -46.2, 9.8, 3.6, "street_tree", 302),
    TreeSpec("T_ST_3", "Trees_Street_and_Perimeter", -41.0, -46.2, 9.4, 3.5, "street_tree", 303),
    TreeSpec("T_ST_4", "Trees_Street_and_Perimeter", -29.0, -46.2, 10.1, 3.7, "street_tree", 304),
    TreeSpec("T_ST_5", "Trees_Street_and_Perimeter", -17.0, -46.2, 9.5, 3.5, "street_tree", 305),
    TreeSpec("T_ST_6", "Trees_Street_and_Perimeter", -6.0, -46.2, 9.0, 3.3, "street_tree", 306),
    TreeSpec("T_ST_7", "Trees_Street_and_Perimeter", 19.8, -46.2, 9.6, 3.6, "street_tree", 307),
    TreeSpec("T_ST_8", "Trees_Street_and_Perimeter", 29.0, -46.2, 10.0, 3.7, "street_tree", 308),
    TreeSpec("T_ST_9", "Trees_Street_and_Perimeter", 39.0, -46.2, 9.3, 3.4, "street_tree", 309),
    TreeSpec("T_ST_10", "Trees_Street_and_Perimeter", 61.5, -46.2, 9.8, 3.6, "street_tree", 310),
    TreeSpec("T_ST_11", "Trees_Street_and_Perimeter", 73.0, -46.2, 9.4, 3.5, "street_tree", 311),
)


BENCH_SPECS: tuple[BenchSpec, ...] = (
    # Along Main Plaza twin tree rows facing the central promenade
    BenchSpec("B_PLAZA_W1", "MAIN_PLAZA", -0.1, -33.5, 90.0),
    BenchSpec("B_PLAZA_W2", "MAIN_PLAZA", -0.1, -26.5, 90.0),
    BenchSpec("B_PLAZA_W3", "MAIN_PLAZA", -0.1, -19.8, 90.0),
    BenchSpec("B_PLAZA_E1", "MAIN_PLAZA", 10.1, -33.5, -90.0),
    BenchSpec("B_PLAZA_E2", "MAIN_PLAZA", 10.1, -26.5, -90.0),
    BenchSpec("B_PLAZA_E3", "MAIN_PLAZA", 10.1, -19.8, -90.0),
    # Along Building I rear alley (directly observed in IMG_7877.HEIC)
    BenchSpec("B_I_REAR1", "I_ALLEY", -39.0, -18.2, 0.0),
    BenchSpec("B_I_REAR2", "I_ALLEY", -33.0, -18.2, 0.0),
    BenchSpec("B_I_REAR3", "I_ALLEY", -27.0, -18.2, 0.0),
    BenchSpec("B_I_REAR4", "I_ALLEY", -21.0, -18.2, 0.0),
    # Inner C Courtyard & GD1 garden benches
    BenchSpec("B_INNER_C1", "INNER_C_COURTYARD", -45.8, 1.5, 90.0),
    BenchSpec("B_INNER_C2", "INNER_C_COURTYARD", -45.8, 10.5, 90.0),
    BenchSpec("B_INNER_C3", "INNER_C_COURTYARD", -39.8, 20.5, -90.0),
    BenchSpec("B_GD1_1", "MAIN_PLAZA", 25.5, -33.8, 180.0),
    BenchSpec("B_GD1_2", "MAIN_PLAZA", 30.0, -33.8, 180.0),
)


# Exactly 5 exported cameras in Campus.blend & Campus.glb:
# Elevated front-left 3/4 overview reveals GD2 past left edge of F while framing Main Gate 227,
# Building I, GD1, B-A courtyard & all 11 buildings cleanly.
# TopView PNG renders 1600x1200 (4:3, render_ortho_scale=184); .blend/.glb store 16:9 ortho_scale=242.
CAMERAS: tuple[CameraSpec, ...] = (
    CameraSpec(
        name="Cam_Overview_34",
        purpose="Góc phối cảnh 3/4 trên cao phía trước-trái (-X) bao trọn đường Nguyễn Văn Cừ, Cổng chính 227, Tòa nhà I, GĐ1, sân B–A, dãy F và hiện rõ toàn khối GĐ2 tách biệt sau dãy F",
        camera_type="PERSP",
        location=(-110.0, -64.0, 320.0),
        target=(-1.0, -7.0, 0.0),
        lens_mm=32.0,
        render_width=1920,
        render_height=1080,
        output_filename="Campus_Overview.png",
    ),
    CameraSpec(
        name="Cam_TopView_Plan",
        purpose="Góc nhìn thẳng đứng trực giao (PNG 1600x1200 4:3; GLB/blend 16:9 ortho_scale=242) khớp hướng sơ đồ bao trọn Nguyễn Văn Cừ tới dãy F và GĐ2",
        camera_type="ORTHO",
        location=(1.0, 1.5, 195.0),
        target=(1.0, 1.5, 0.0),
        ortho_scale=242.0,
        render_ortho_scale=184.0,
        render_width=1600,
        render_height=1200,
        output_filename="Campus_TopView.png",
    ),
    CameraSpec(
        name="Cam_EyeLevel_MainGate",
        purpose="Góc nhìn tầm mắt người đi bộ (Z = 1.65 m) từ ngoài Cổng 227 nhìn xuyên hàng cây đôi tới cột cờ và dãy F",
        camera_type="PERSP",
        location=(5.0, -49.5, 1.65),
        target=(5.0, 18.0, 6.5),
        lens_mm=28.0,
    ),
    CameraSpec(
        name="Cam_EyeLevel_Courtyard_BA",
        purpose="Góc nhìn tầm mắt trên trục sân trước hướng vào sân B–A thu trọn bệ đá cột cờ lẫn lá cờ đỏ sao vàng, dãy B bên trái, dãy A bên phải và dãy F",
        camera_type="PERSP",
        location=(5.0, -27.5, 1.65),
        target=(5.0, 16.0, 13.0),
        lens_mm=21.0,
    ),
    CameraSpec(
        name="Cam_EyeLevel_BuildingI_Plaza",
        purpose="Góc nhìn tầm mắt từ sân trước hướng lên Tòa nhà I với cột sảnh đỏ cam, băng quả trám trắng ngang và bậc thang rộng",
        camera_type="PERSP",
        location=(-6.5, -45.5, 1.65),
        target=(-27.0, -27.5, 13.5),
        lens_mm=26.0,
    ),
)


# Separate optional QA close-up cameras (NEVER exported into Campus.blend or Campus.glb)
# Gate stepped back ~22% for full 227 pillar & right blue wall margins;
# GD1 placed on building side of east tree row (X=14.3 > tree line X=12.2) so both doors are 100% unobstructed.
QA_CLOSEUP_CAMERAS: tuple[CameraSpec, ...] = (
    CameraSpec(
        name="QA_Cam_Gate227",
        purpose="Ảnh cận cảnh QA lùi rộng ~22% lấy trọn trụ 227, lối mở Cổng chính, cổng sắt tối màu và biểu trưng chính thức hcmus-gate-logo.png kèm biên thoáng hai bên",
        camera_type="PERSP",
        location=(7.7, -59.5, 2.5),
        target=(7.8, -43.0, 2.2),
        lens_mm=26.0,
        render_width=1280,
        render_height=720,
        output_filename="QA_Closeup_Gate227.png",
    ),
    CameraSpec(
        name="QA_Cam_GD1_West",
        purpose="Ảnh cận cảnh QA đặt phía trong hàng cây gần GĐ1 (X=14.3) để cả 2 cửa lớn khung gỗ kính tối, lối tiếp cận phẳng không bậc thang và lam đỏ hiển thị không bị cây che",
        camera_type="PERSP",
        location=(14.3, -22.0, 2.0),
        target=(20.0, -22.0, 3.1),
        lens_mm=15.5,
        render_width=1280,
        render_height=720,
        output_filename="QA_Closeup_GD1_West.png",
    ),
)


# Default saved 3D Viewport framing (elevated front-left 3/4 hero view matching Cam_Overview_34)
VIEWPORT_DEFAULT: dict[str, Any] = {
    "eye": (-110.0, -64.0, 320.0),
    "target": (-1.0, -7.0, 0.0),
    "lens_mm": 33.0,
    "shading_type": "SOLID",
    "color_type": "MATERIAL",
    "light": "STUDIO",
    "shadow_intensity": 0.45,
    "background_color": (0.82, 0.88, 0.95),
}


ADJACENCY_RULES: tuple[dict[str, str], ...] = (
    {
        "id": "F_SPANS_H_C_B_A_E",
        "description": "Dãy F ở phía hậu (+Y) trải dài bao trọn toàn bộ dãy H, C, B, A và E",
    },
    {
        "id": "LEFT_CORRIDOR_ONLY_C_AND_H_NO_CANTEEN",
        "description": "Theo xác nhận thực địa mới nhất của người dùng: loại bỏ khối Căng tin ở phía trước dãy H (để trống làm sân mở); dải biên trái giữa Tòa nhà I và dãy F chỉ gồm dãy C và dãy H",
    },
    {
        "id": "GD2_REAR_LEFT",
        "description": "GĐ2 vẫn tồn tại ở góc hậu-trái (-X, +Y) phía sau dãy H và đầu trái dãy F, nối dãy F bằng lối đi có mái che",
    },
    {
        "id": "I_FRONT_LEFT_IN_FRONT_OF_C_AND_CB",
        "description": "Tòa nhà I (11 tầng, cao nhất) nằm trước-trái (-X, -Y), trực diện phía trước dãy C và mái vòm C–B",
    },
    {
        "id": "GD1_INFO_PARKING_IT_FRONT_RIGHT",
        "description": "GĐ1 và Văn phòng thông tin nằm phía phải sân chính; Cổng vào bãi giữ xe (+X) nằm giữa GĐ1/Văn phòng thông tin và Trung tâm Tin học ở biên xa bên phải",
    },
    {
        "id": "MAIN_GATE_ALIGNED_BA_AXIS",
        "description": "Khoảng mở Cổng chính 227 (X=0.8..9.2), hàng cây đôi, bệ cột cờ đầu sân B–A và sảnh trung tâm dãy F thẳng trục trung tâm X=5.0",
    },
    {
        "id": "PARKING_GATE_RIGHT_OF_MAIN_AND_ATM_LEFT",
        "description": "Cổng vào bãi giữ xe nằm bên phải (+X, x≈410px trên sơ đồ) Cổng chính (x≈275px); bên trái (-X, x≈106px) là khu ATM / lối phụ không gắn nhãn giữ xe",
    },
    {
        "id": "HISTORIC_A_BETWEEN_B_AND_E",
        "description": "Dãy A mái trên sẫm màu + hiên ngói đỏ 3 tầng nằm giữa dãy B (trái) và dãy E (phải), thấp hơn rõ rệt hai dãy 5 tầng hai bên",
    },
)


SURVEY_OBSERVATIONS: tuple[dict[str, Any], ...] = (
    {
        "source": "../References/Map/Sơ đồ trường.jpg + xác nhận cập nhật trực tiếp từ người dùng",
        "kind": "map_with_user_override",
        "observations": (
            "Xác định bố cục tổng thể theo quy ước mặt bằng: đường Nguyễn Văn Cừ phía dưới (-Y), "
            "Cổng chính 227 ở giữa (x≈275px) dẫn qua hai hàng cây vào bệ cột cờ đầu sân B–A.",
            "Cổng vào bãi giữ xe nằm BÊN PHẢI Cổng chính (+X, nhãn sơ đồ tại x≈410px), kẹp giữa GĐ1 / Văn phòng thông tin và Trung tâm Tin học ở biên xa bên phải.",
            "Phía trái mặt tiền (-X, x≈106px) là khu vực ATM và lối phụ dọc hông trái Tòa nhà I (không có nhãn bãi giữ xe).",
            "Cập nhật người dùng thay thế sơ đồ cũ: loại bỏ khối Căng tin ở phía trước dãy H (để trống làm sân lát gạch và cây xanh mở); giữ nguyên dãy C, dãy H ở biên trái và xác nhận GĐ2 vẫn tồn tại sau dãy F/H (tổng 11 công trình).",
        ),
    },
    {
        "source": "../References/Videos/ (khung hình kiểm chứng tại mốc 00:04), ../CampusTools/review/gate-vietjack.png và Blender/Campus/Blockout/hcmus-gate-logo.png",
        "kind": "video_and_logo_reference",
        "observations": (
            "20261225_165435.mp4 (00:04), vid0.jpg & gate-vietjack.png: Cổng chính 227 hở phía trên (không mái bắc ngang), trụ trắng trái ghi 227, cánh cổng sắt tối màu, tường xanh dương bên phải gắn logo trắng chính thức hcmus-gate-logo.png (206×65).",
            "20261225_165625.mp4 (00:04) & vid6.jpg: Tòa nhà I với hệ cột sảnh lớn màu đỏ cam, mái sảnh đỏ cam đua rộng, băng lam ô quả trám trắng chạy ngang ngay dưới mái sảnh và bậc tam cấp rộng.",
            "20261225_165704.mp4 (00:04) & vid5.jpg: GĐ1 màu kem 2 tầng với nhịp lam đứng đỏ gạch, lối vào mặt trái (-X) phẳng ngang sân (không bậc thang) có 2 cửa lớn khung gỗ kính tối dưới mái đón ngang.",
            "20261225_170003.mp4 (00:04): Hai hàng cây bóng mát cổ thụ dọc sân trước.",
            "20261225_170142.mp4 (00:04): Bảng 'NHÀ XE CÁN BỘ NHÂN VIÊN' và mái vòm C–B.",
        ),
    },
    {
        "source": "../References/Photos/IMG_7875.HEIC..IMG_7883.HEIC (30 ảnh HEIC 7875–7904 đã giải mã kiểm chứng)",
        "kind": "photo",
        "observations": (
            "IMG_7877.HEIC: Hẻm ngang giữa mặt sau Tòa nhà I (bên trái, mảng tường nhấn đỏ cam + băng rôn xanh + dãy ghế đá trắng) và đầu trước dãy C (bên phải).",
            "IMG_7879.HEIC, IMG_7881.HEIC: Mái vòm cong tối màu có các ô lấy sáng trắng nối liền đỉnh dãy C và dãy B, hành lang mở dãy C quay vào mái vòm (+X), cổng vòm trắng-xanh 'NHÀ XE CÁN BỘ NHÂN VIÊN' và dải kính cầu thang dọc đầu trước dãy C kèm chữ C đỏ.",
            "IMG_7876.HEIC, IMG_7883.HEIC: Dãy B 5 tầng màu kem, chữ B đỏ gắn góc tường, hành lang mở có cờ đỏ nhỏ treo đều theo từng tầng.",
        ),
    },
    {
        "source": "../References/Photos/IMG_7884.HEIC..IMG_7904.HEIC",
        "kind": "photo",
        "observations": (
            "IMG_7886.HEIC, IMG_7889.HEIC, IMG_7890.HEIC, IMG_7893.HEIC, IMG_7899.HEIC: Dãy A 3 tầng kiểu Đông Dương tường vàng kem, mái chính trên cùng dốc nông sẫm màu có kèo gỗ tam giác dưới mái hiên, mái hiên ngói đỏ tầng trệt trên hàng cột vuông kèm chóp mái trên cửa, đai mái ngói đỏ tầng 2, cửa chớp gỗ và chữ A đỏ.",
            "IMG_7887.HEIC, IMG_7888.HEIC: Cột cờ trên bệ đá tròn giật cấp đặt ngay đầu sân B–A; nhìn dọc sân B–A thấy cây cổ thụ tán rất rộng chắn trước dãy F.",
            "IMG_7891.HEIC, IMG_7892.HEIC: Sảnh trung tâm dãy F 5 tầng với chữ F đỏ và mái đón màu đỏ đô mang dòng chữ 'TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN'.",
            "IMG_7885.HEIC, IMG_7898.HEIC, IMG_7901.HEIC, IMG_7903.HEIC: Dãy E 5 tầng phía phải dãy A, chữ E đỏ trên góc ban công, cầu thang kính dọc và cây cổ thụ trong bồn gạch đỏ giữa hẻm A–E.",
            "IMG_7895.HEIC, IMG_7896.HEIC: Không gian tự học với bàn ghế gỗ dưới mái vòm C–B nhìn thẳng về mặt sau màu đỏ cam-be của Tòa nhà I.",
        ),
    },
)


SURVEY_GAPS: tuple[dict[str, str], ...] = (
    {
        "area": "Dãy H và Giảng đường 2 (GĐ2, biên hậu-trái)",
        "gap": "Chưa có ảnh chụp cận cảnh mặt đứng ngoài của dãy H và GĐ2 trong bộ ảnh/video hiện tại.",
        "assumption": "Giữ nguyên dãy H, dãy C và GĐ2 (kèm lối nối có mái che sang dãy F) theo xác nhận người dùng; chỉ bỏ khối Căng tin phía trước dãy H và giữ khoảng đất trống làm sân/cây xanh mở.",
    },
    {
        "area": "Trung tâm Tin học, Văn phòng thông tin & Cổng bãi giữ xe (+X)",
        "gap": "Thiếu ảnh chụp trực diện khu vực biên phải mặt đường Nguyễn Văn Cừ và mặt tiền Trung tâm Tin học.",
        "assumption": "Đặt Cổng vào bãi giữ xe tại +X giữa GĐ1/Văn phòng thông tin và Trung tâm Tin học đúng nhãn x≈410px trên Sơ đồ trường.jpg; dựng khối Trung tâm Tin học 6 tầng hiện đại theo vị trí sơ đồ.",
    },
    {
        "area": "Khu ATM / lối phụ biên trái (-X) và kích thước đo thực địa",
        "gap": "Chưa có ảnh cận cảnh điểm ATM bên trái Tòa nhà I và chưa có số đo băng thước/trắc địa phương vị thật của toàn lô đất.",
        "assumption": "Quy ước trục +/-X, +/-Y chỉ theo hướng sơ đồ mặt bằng; tổng kích thước (~132 m × 90 m) hiệu chuẩn từ chiều cao tầng chuẩn và tỷ lệ sơ đồ.",
    },
    {
        "area": "Mặt hậu ngoài dãy F (+Y)",
        "gap": "Chưa có ảnh mặt ngoài tường rào phía hậu dãy F trong bộ ảnh hiện có.",
        "assumption": "Giữ dải cây xanh và tường rào hậu gọn sạch sau dãy F, không dựng thêm khối ngoài phạm vi xác nhận.",
    },
)


def check_no_building_overlaps(min_clearance: float = 0.0) -> list[str]:
    """Return list of human-readable overlap violations between building footprints."""
    violations: list[str] = []
    for i, a in enumerate(BUILDINGS):
        for b in BUILDINGS[i + 1 :]:
            ox = min(a.x1, b.x1) - max(a.x0, b.x0)
            oy = min(a.y1, b.y1) - max(a.y0, b.y0)
            if ox > -min_clearance and oy > -min_clearance:
                if ox > 1e-6 and oy > 1e-6:
                    violations.append(
                        f"Overlap between {a.id} and {b.id}: dx={ox:.2f}m, dy={oy:.2f}m"
                    )
    return violations


def check_spatial_invariants() -> dict[str, bool]:
    """Verify every required campus adjacency and proportional invariant for the 11-building layout."""
    b = BUILDINGS_BY_ID
    gate_main = next(g for g in GATES if g.id == "GATE_MAIN")
    gate_park = next(g for g in GATES if g.id == "GATE_PARKING")
    gate_left = next(g for g in GATES if g.id == "GATE_LEFT_ATM")

    f_spans_all = all(
        b["F"].x0 <= b[k].x0 and b[k].x1 <= b["F"].x1 and b[k].y1 <= b["F"].y0 + 1e-6
        for k in ("H", "C", "B", "A", "E")
    )
    left_corridor_only_c_and_h_no_canteen = (
        len(BUILDINGS) == 11
        and "CANTEEN" not in b
        and "GD2" in b
        and {
            x.id
            for x in BUILDINGS
            if x.x1 <= b["B"].x0 and x.y0 >= b["I"].y1 and x.y1 <= b["F"].y0 + 1e-6
        }
        == {"C", "H"}
    )
    gd2_rear_left = b["GD2"].y0 > b["F"].y1 and b["GD2"].x1 <= b["C"].x0
    i_tallest_front_left = (
        b["I"].height == max(x.height for x in BUILDINGS)
        and b["I"].x1 < gate_main.x_center
        and b["I"].y1 < b["C"].y0
        and b["I"].x0 < b["C"].x0
        and b["I"].x1 > CB_VAULT_CANOPY["x0"]
    )
    right_front_order = (
        gate_main.x_center < b["GD1"].x0
        and b["GD1"].x1 < b["INFO"].x0
        and b["INFO"].x1 < gate_park.x_center
        and gate_park.x_center < b["IT"].x0
    )
    ba_center_x = 0.5 * (b["B"].x1 + b["A"].x0)
    main_axis_aligned = (
        abs(gate_main.x_center - ba_center_x) < 1.0
        and abs(FLAGPOLE_POS[0] - ba_center_x) < 1.0
    )
    parking_right_and_atm_left = (
        gate_left.x_center < b["I"].x0
        and gate_left.x_center < gate_main.x_center
        and gate_main.x_center < b["GD1"].x1
        and b["GD1"].x1 < gate_park.x_center
        and gate_park.x_center < b["IT"].x0
        and "giữ xe" not in gate_left.name_vi.lower()
        and "giữ xe" not in gate_left.sign_text.lower()
    )
    a_between_b_and_e = (
        b["B"].x1 < b["A"].x0
        and b["A"].x1 < b["E"].x0
        and b["A"].height < b["B"].height
        and b["A"].height < b["E"].height
    )
    ba_courtyard = next(c for c in COURTYARDS if c.id == "BA_COURTYARD")
    spine_road = next(r for r in ROUTES if r.id == "SPINE_CROSS_CAMPUS")
    flagpole_inside_ba_clear_of_road = (
        ba_courtyard.x0 < FLAGPOLE_POS[0] < ba_courtyard.x1
        and FLAGPOLE_POS[1] - FLAGPOLE_PEDESTAL_RADIUS > spine_road.y1
        and ba_courtyard.y0 < FLAGPOLE_POS[1] < ba_courtyard.y1
    )
    return {
        "no_building_overlaps": len(check_no_building_overlaps()) == 0,
        "F_SPANS_H_C_B_A_E": f_spans_all,
        "LEFT_CORRIDOR_ONLY_C_AND_H_NO_CANTEEN": left_corridor_only_c_and_h_no_canteen,
        "GD2_REAR_LEFT": gd2_rear_left,
        "I_FRONT_LEFT_IN_FRONT_OF_C_AND_CB": i_tallest_front_left,
        "GD1_INFO_PARKING_IT_FRONT_RIGHT": right_front_order,
        "MAIN_GATE_ALIGNED_BA_AXIS": main_axis_aligned,
        "FLAGPOLE_INSIDE_BA_COURTYARD": flagpole_inside_ba_clear_of_road,
        "PARKING_GATE_RIGHT_OF_MAIN_AND_ATM_LEFT": parking_right_and_atm_left,
        "HISTORIC_A_BETWEEN_B_AND_E": a_between_b_and_e,
    }


def _vec_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vec_dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vec_cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vec_norm(a: tuple[float, float, float]) -> tuple[float, float, float]:
    length = math.sqrt(_vec_dot(a, a))
    if length < 1e-12:
        return (0.0, 0.0, 0.0)
    return (a[0] / length, a[1] / length, a[2] / length)


def project_point_to_camera(
    point: tuple[float, float, float],
    camera: CameraSpec,
    sensor_width_mm: float = 36.0,
    *,
    aspect_override: float | None = None,
    ortho_scale_override: float | None = None,
) -> tuple[float, float, float]:
    """Project a 3D world point into camera NDC ``(ndc_x, ndc_y, depth)``."""
    fwd = _vec_norm(_vec_sub(camera.target, camera.location))
    world_up = (0.0, 1.0, 0.0) if abs(fwd[2]) > 0.999 else (0.0, 0.0, 1.0)
    right = _vec_norm(_vec_cross(fwd, world_up))
    up = _vec_norm(_vec_cross(right, fwd))

    rel = _vec_sub(point, camera.location)
    cam_x = _vec_dot(rel, right)
    cam_y = _vec_dot(rel, up)
    depth = _vec_dot(rel, fwd)
    aspect = aspect_override if aspect_override is not None else (camera.render_width / float(camera.render_height))

    if camera.camera_type == "ORTHO":
        scale = ortho_scale_override
        if scale is None:
            scale = camera.render_ortho_scale if camera.render_ortho_scale is not None else camera.ortho_scale
        half_w = scale * 0.5
        half_h = half_w / aspect
        return (cam_x / half_w, cam_y / half_h, depth)

    if depth <= 1e-6:
        return (999.0, 999.0, depth)
    half_fov_x = sensor_width_mm / (2.0 * camera.lens_mm)
    half_fov_y = half_fov_x / aspect
    return (cam_x / (depth * half_fov_x), cam_y / (depth * half_fov_y), depth)


def _ray_hits_aabb(
    origin: tuple[float, float, float],
    target: tuple[float, float, float],
    box: tuple[float, float, float, float, float, float],
) -> bool:
    """Return True if segment ``origin -> target`` intersects axis-aligned ``box`` strictly before ``target``."""
    x0, y0, z0, x1, y1, z1 = box
    dx, dy, dz = _vec_sub(target, origin)
    tmin, tmax = 0.0, 1.0
    for o, d, lo, hi in ((origin[0], dx, x0, x1), (origin[1], dy, y0, y1), (origin[2], dz, z0, z1)):
        if abs(d) < 1e-9:
            if o < lo or o > hi:
                return False
        else:
            t1, t2 = (lo - o) / d, (hi - o) / d
            if t1 > t2:
                t1, t2 = t2, t1
            tmin = max(tmin, t1)
            tmax = min(tmax, t2)
            if tmin > tmax:
                return False
    return 1e-4 < tmin < 0.999


def check_gd2_visibility_from_overview(
    margin: float = 0.90,
    min_roof_ratio: float = 0.85,
    nx: int = 20,
    ny: int = 10,
) -> dict[str, Any]:
    """Verify GD2 is unmistakably readable as a distinct block in Cam_Overview_34 using a 200-pt actual-Z roof grid."""
    cam = next(c for c in CAMERAS if c.name == "Cam_Overview_34")
    gd2 = BUILDINGS_BY_ID["GD2"]
    # Parapet-accurate occluder AABBs matching built geometry overhangs
    occluders: list[tuple[str, tuple[float, float, float, float, float, float]]] = []
    for b in BUILDINGS:
        if b.id == "GD2":
            continue
        pad = 0.25 if b.id in ("I", "F", "H", "C", "B", "E") else 0.45
        occluders.append((b.id, (b.x0 - pad, b.y0 - pad, 0.0, b.x1 + pad, b.y1 + pad, b.height)))

    total_roof = nx * ny
    vis_roof = 0
    total_upper = 0
    vis_upper = 0
    for ix in range(nx):
        sx = gd2.x0 + (gd2.x1 - gd2.x0) * (ix + 0.5) / float(nx)
        for iy in range(ny):
            sy = gd2.y0 + (gd2.y1 - gd2.y0) * (iy + 0.5) / float(ny)
            in_upper = (gd2.x0 + 2.0 <= sx <= gd2.x1 - 2.0) and (gd2.y0 + 1.4 <= sy <= gd2.y1 - 1.4)
            sz = gd2.height if in_upper else (gd2.height - 1.8)
            if in_upper:
                total_upper += 1
            pt = (sx, sy, sz)
            px, py, depth = project_point_to_camera(pt, cam)
            if depth <= 0.0 or abs(px) > margin or abs(py) > margin:
                continue
            if not any(_ray_hits_aabb(cam.location, pt, box) for _, box in occluders):
                vis_roof += 1
                if in_upper:
                    vis_upper += 1

    # Also check GD2's west wall facade & south clerestory ribbon so it reads as a 3D standalone block
    west_pts = [(gd2.x0, gd2.y0 + 1.0 + (gd2.y1 - gd2.y0 - 2.0) * (i / 5.0), 5.0) for i in range(6)]
    south_clere_pts = [(gd2.x0 + 3.0 + (gd2.x1 - gd2.x0 - 6.0) * (i / 5.0), gd2.y0 + 1.4, gd2.height - 0.8) for i in range(6)]
    vis_west = sum(1 for pt in west_pts if not any(_ray_hits_aabb(cam.location, pt, box) for _, box in occluders))
    vis_clere = sum(1 for pt in south_clere_pts if not any(_ray_hits_aabb(cam.location, pt, box) for _, box in occluders))

    roof_ratio = vis_roof / float(total_roof)
    visible = (
        roof_ratio >= min_roof_ratio
        and vis_upper == total_upper
        and vis_west >= 5
        and vis_clere >= 5
    )
    return {
        "visible": visible,
        "visible_roof_points": vis_roof,
        "total_roof_points": total_roof,
        "visible_roof_ratio": round(roof_ratio, 3),
        "visible_upper_roof_points": vis_upper,
        "total_upper_roof_points": total_upper,
        "visible_west_facade_points": vis_west,
        "visible_south_clerestory_points": vis_clere,
    }


def check_ba_camera_includes_flagpole_and_cloth(margin: float = 0.90) -> dict[str, Any]:
    """Verify Cam_EyeLevel_Courtyard_BA frames both flagpole granite plinth and waving flag cloth."""
    cam = next(c for c in CAMERAS if c.name == "Cam_EyeLevel_Courtyard_BA")
    fx, fy = FLAGPOLE_POS
    key_points = {
        "plinth_front_base": (fx, fy - FLAGPOLE_PEDESTAL_RADIUS, 0.0),
        "plinth_top": (fx, fy, 0.72),
        "flag_bottom_inner": (fx + 0.08, fy, 13.70),
        "flag_top_outer": (fx + 2.96, fy, 15.55),
    }
    projected: dict[str, tuple[float, float]] = {}
    out: list[str] = []
    for name, pt in key_points.items():
        nx, ny, depth = project_point_to_camera(pt, cam)
        projected[name] = (round(nx, 3), round(ny, 3))
        if depth <= 0.0 or abs(nx) > margin or abs(ny) > margin:
            out.append(f"{name} -> ({nx:.3f}, {ny:.3f}, d={depth:.1f})")
    return {
        "all_in_frame": len(out) == 0,
        "projected": projected,
        "out_of_bounds": out,
    }


def check_camera_framing(
    camera_name: str,
    margin: float = 0.92,
    include_site_corners: bool = True,
    *,
    aspect_override: float | None = None,
    ortho_scale_override: float | None = None,
) -> dict[str, Any]:
    """Check whether all buildings, gates, and optional site ground corners sit inside ``[-margin, margin]``."""
    cam = next(c for c in CAMERAS if c.name == camera_name)
    out_of_bounds: list[str] = []
    max_abs_x = 0.0
    max_abs_y = 0.0

    for b in BUILDINGS:
        corners = [
            (x, y, z)
            for x in (b.x0, b.x1)
            for y in (b.y0, b.y1)
            for z in (0.0, b.height)
        ]
        for pt in corners:
            nx, ny, depth = project_point_to_camera(
                pt, cam, aspect_override=aspect_override, ortho_scale_override=ortho_scale_override
            )
            max_abs_x = max(max_abs_x, abs(nx))
            max_abs_y = max(max_abs_y, abs(ny))
            if depth <= 0.0 or abs(nx) > margin or abs(ny) > margin:
                out_of_bounds.append(f"{b.id}@{pt} -> ({nx:.3f}, {ny:.3f}, d={depth:.1f})")
                break

    for g in GATES:
        for pt in ((g.x_center - g.width * 0.5, g.y_line, 0.0), (g.x_center + g.width * 0.5, g.y_line, g.height)):
            nx, ny, depth = project_point_to_camera(
                pt, cam, aspect_override=aspect_override, ortho_scale_override=ortho_scale_override
            )
            max_abs_x = max(max_abs_x, abs(nx))
            max_abs_y = max(max_abs_y, abs(ny))
            if depth <= 0.0 or abs(nx) > margin or abs(ny) > margin:
                out_of_bounds.append(f"{g.id}@{pt} -> ({nx:.3f}, {ny:.3f}, d={depth:.1f})")
                break

    if include_site_corners:
        sb = SITE_BASE_BOUNDS
        site_pts = [
            (sb["x0"], sb["y0"], 0.0),
            (sb["x1"], sb["y0"], 0.0),
            (sb["x0"], sb["y1"], 0.0),
            (sb["x1"], sb["y1"], 0.0),
        ]
        for pt in site_pts:
            nx, ny, depth = project_point_to_camera(
                pt, cam, aspect_override=aspect_override, ortho_scale_override=ortho_scale_override
            )
            max_abs_x = max(max_abs_x, abs(nx))
            max_abs_y = max(max_abs_y, abs(ny))
            if depth <= 0.0 or abs(nx) > margin or abs(ny) > margin:
                out_of_bounds.append(f"SITE@{pt} -> ({nx:.3f}, {ny:.3f}, d={depth:.1f})")

    return {
        "camera": camera_name,
        "all_in_frame": len(out_of_bounds) == 0,
        "max_abs_ndc_x": round(max_abs_x, 3),
        "max_abs_ndc_y": round(max_abs_y, 3),
        "out_of_bounds": out_of_bounds,
    }
