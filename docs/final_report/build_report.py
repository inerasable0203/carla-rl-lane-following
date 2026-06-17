from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs" / "final_report"
SLIDE_DIR = OUT_DIR / "slide_images"
DOCX_PATH = OUT_DIR / "강화학습개론_최종보고서_이지훈_최지욱.docx"
MD_PATH = OUT_DIR / "강화학습개론_최종보고서_원문.md"
EMU_PER_INCH = 914400


def x(text: object) -> str:
    return escape(str(text), {'"': "&quot;"})


def natural_slide_key(path: Path) -> int:
    match = re.search(r"(\d+)", path.stem)
    return int(match.group(1)) if match else 9999


class DocxBuilder:
    def __init__(self) -> None:
        self.body: list[str] = []
        self.rels: list[tuple[str, str, Path]] = []
        self.image_id = 1
        self.table_no = 1

    def rpr(
        self,
        *,
        bold: bool = False,
        italic: bool = False,
        size: float | None = None,
        color: str | None = None,
        font: str = "맑은 고딕",
    ) -> str:
        parts = [
            f'<w:rFonts w:ascii="{x(font)}" w:hAnsi="{x(font)}" '
            f'w:eastAsia="{x(font)}" w:cs="{x(font)}"/>'
        ]
        if bold:
            parts.append("<w:b/>")
        if italic:
            parts.append("<w:i/>")
        if color:
            parts.append(f'<w:color w:val="{x(color)}"/>')
        if size:
            val = int(size * 2)
            parts.append(f'<w:sz w:val="{val}"/><w:szCs w:val="{val}"/>')
        return "<w:rPr>" + "".join(parts) + "</w:rPr>"

    def run(
        self,
        text: str,
        *,
        bold: bool = False,
        italic: bool = False,
        size: float | None = None,
        color: str | None = None,
        font: str = "맑은 고딕",
    ) -> str:
        preserve = ' xml:space="preserve"' if text.startswith(" ") or text.endswith(" ") else ""
        return (
            f"<w:r>{self.rpr(bold=bold, italic=italic, size=size, color=color, font=font)}"
            f"<w:t{preserve}>{x(text)}</w:t></w:r>"
        )

    def p_xml(
        self,
        runs: list[str],
        *,
        style: str | None = None,
        align: str | None = None,
        before: int = 0,
        after: int = 120,
        line: int = 276,
        indent_left: int | None = None,
        hanging: int | None = None,
    ) -> str:
        ppr: list[str] = []
        if style:
            ppr.append(f'<w:pStyle w:val="{style}"/>')
        if align:
            ppr.append(f'<w:jc w:val="{align}"/>')
        if before or after or line:
            ppr.append(
                f'<w:spacing w:before="{before}" w:after="{after}" '
                f'w:line="{line}" w:lineRule="auto"/>'
            )
        if indent_left is not None or hanging is not None:
            attrs = []
            if indent_left is not None:
                attrs.append(f'w:left="{indent_left}"')
            if hanging is not None:
                attrs.append(f'w:hanging="{hanging}"')
            ppr.append("<w:ind " + " ".join(attrs) + "/>")
        ppr_xml = "<w:pPr>" + "".join(ppr) + "</w:pPr>" if ppr else ""
        return "<w:p>" + ppr_xml + "".join(runs) + "</w:p>"

    def para(
        self,
        text: str = "",
        *,
        style: str | None = None,
        align: str | None = None,
        bold: bool = False,
        italic: bool = False,
        size: float | None = None,
        color: str | None = None,
        before: int = 0,
        after: int = 120,
        line: int = 276,
        font: str = "맑은 고딕",
    ) -> None:
        if text == "":
            self.body.append(self.p_xml([], style=style, align=align, before=before, after=after, line=line))
            return
        for idx, part in enumerate(str(text).split("\n")):
            self.body.append(
                self.p_xml(
                    [self.run(part, bold=bold, italic=italic, size=size, color=color, font=font)],
                    style=style,
                    align=align,
                    before=before if idx == 0 else 0,
                    after=after,
                    line=line,
                )
            )

    def bullet(self, text: str) -> None:
        self.body.append(self.p_xml([self.run("- " + text)], indent_left=360, hanging=240, after=80))

    def heading1(self, text: str) -> None:
        self.para(text, style="Heading1", before=260, after=180)

    def heading2(self, text: str) -> None:
        self.para(text, style="Heading2", before=220, after=120)

    def caption(self, text: str) -> None:
        self.para(text, style="Caption", align="center", after=180)

    def page_break(self) -> None:
        self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def add_image(self, path: Path, *, width_in: float = 6.2, caption: str | None = None) -> None:
        if not path.exists():
            return
        rid = f"rId{len(self.rels) + 1}"
        media_name = f"image_{len(self.rels) + 1:03d}{path.suffix.lower()}"
        self.rels.append((rid, media_name, path))
        cx = int(width_in * EMU_PER_INCH)
        cy = int(width_in * 9 / 16 * EMU_PER_INCH)
        doc_pr_id = self.image_id
        self.image_id += 1
        self.body.append(
            f"""
<w:p>
  <w:pPr><w:jc w:val="center"/><w:spacing w:before="80" w:after="80"/></w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
        <wp:extent cx="{cx}" cy="{cy}"/>
        <wp:effectExtent l="0" t="0" r="0" b="0"/>
        <wp:docPr id="{doc_pr_id}" name="{x(path.stem)}"/>
        <wp:cNvGraphicFramePr>
          <a:graphicFrameLocks noChangeAspect="1" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>
        </wp:cNvGraphicFramePr>
        <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
              <pic:nvPicPr><pic:cNvPr id="0" name="{x(media_name)}"/><pic:cNvPicPr/></pic:nvPicPr>
              <pic:blipFill>
                <a:blip r:embed="{rid}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>
                <a:stretch><a:fillRect/></a:stretch>
              </pic:blipFill>
              <pic:spPr>
                <a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>"""
        )
        if caption:
            self.caption(caption)

    def table(self, rows: list[list[str]], *, widths: list[int] | None = None, caption: str | None = None) -> None:
        if caption:
            self.caption(f"표 {self.table_no}. {caption}")
            self.table_no += 1
        if not rows:
            return
        ncols = max(len(row) for row in rows)
        widths = widths or [int(9000 / ncols)] * ncols
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths[:ncols])
        tr_xml = []
        for row_idx, row in enumerate(rows):
            cells = []
            for col_idx in range(ncols):
                value = row[col_idx] if col_idx < len(row) else ""
                shade = '<w:shd w:fill="D9EAF7"/>' if row_idx == 0 else ""
                cell_p = self.p_xml([self.run(value, bold=row_idx == 0, size=9.5)], after=60, line=240)
                width = widths[min(col_idx, len(widths) - 1)]
                cells.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shade}</w:tcPr>{cell_p}</w:tc>')
            tr_xml.append("<w:tr>" + "".join(cells) + "</w:tr>")
        self.body.append(
            f"""
<w:tbl>
  <w:tblPr>
    <w:tblW w:w="0" w:type="auto"/>
    <w:tblBorders>
      <w:top w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>
      <w:left w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>
      <w:bottom w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>
      <w:right w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>
      <w:insideH w:val="single" w:sz="4" w:space="0" w:color="D9D9D9"/>
      <w:insideV w:val="single" w:sz="4" w:space="0" w:color="D9D9D9"/>
    </w:tblBorders>
    <w:tblLook w:firstRow="1" w:noHBand="0" w:noVBand="1"/>
  </w:tblPr>
  <w:tblGrid>{grid}</w:tblGrid>
  {''.join(tr_xml)}
</w:tbl>"""
        )
        self.para("", after=100)

    def document_xml(self) -> str:
        sect = """<w:sectPr>
<w:pgSz w:w="11906" w:h="16838"/>
<w:pgMar w:top="1440" w:right="1260" w:bottom="1440" w:left="1260" w:header="720" w:footer="720" w:gutter="0"/>
<w:cols w:space="720"/>
<w:docGrid w:linePitch="360"/>
</w:sectPr>"""
        return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:w10="urn:schemas-microsoft-com:office:word" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml" xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk" xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" mc:Ignorable="w14 w15 wp14">
<w:body>{''.join(self.body)}{sect}</w:body>
</w:document>"""

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml())
            zf.writestr("_rels/.rels", package_rels_xml())
            zf.writestr("docProps/core.xml", core_xml())
            zf.writestr("docProps/app.xml", app_xml())
            zf.writestr("word/document.xml", self.document_xml())
            zf.writestr("word/styles.xml", styles_xml())
            zf.writestr("word/settings.xml", settings_xml())
            zf.writestr("word/_rels/document.xml.rels", document_rels_xml(self.rels))
            for _, media_name, src in self.rels:
                zf.write(src, f"word/media/{media_name}")


def content_types_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""


def package_rels_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""


def document_rels_xml(rels: list[tuple[str, str, Path]]) -> str:
    images = "".join(
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{x(media)}"/>'
        for rid, media, _ in rels
    )
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{images}</Relationships>"""


def core_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>CARLA 기반 Lane Following 강화학습 연구 보고서</dc:title>
<dc:creator>이지훈, 최지욱</dc:creator>
<cp:lastModifiedBy>Codex</cp:lastModifiedBy>
<dcterms:created xsi:type="dcterms:W3CDTF">2026-06-17T00:00:00Z</dcterms:created>
<dcterms:modified xsi:type="dcterms:W3CDTF">2026-06-17T00:00:00Z</dcterms:modified>
</cp:coreProperties>"""


def app_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
<Application>Microsoft Word</Application>
<DocSecurity>0</DocSecurity>
<ScaleCrop>false</ScaleCrop>
<Company></Company>
<LinksUpToDate>false</LinksUpToDate>
<SharedDoc>false</SharedDoc>
<HyperlinksChanged>false</HyperlinksChanged>
<AppVersion>16.0000</AppVersion>
</Properties>"""


def settings_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:zoom w:percent="100"/>
<w:defaultTabStop w:val="720"/>
<w:characterSpacingControl w:val="doNotCompress"/>
</w:settings>"""


def styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults>
  <w:rPrDefault><w:rPr><w:rFonts w:ascii="맑은 고딕" w:hAnsi="맑은 고딕" w:eastAsia="맑은 고딕" w:cs="맑은 고딕"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr></w:rPrDefault>
  <w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault>
</w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:jc w:val="center"/><w:spacing w:before="360" w:after="240"/></w:pPr><w:rPr><w:rFonts w:ascii="맑은 고딕" w:hAnsi="맑은 고딕" w:eastAsia="맑은 고딕"/><w:b/><w:color w:val="1F4E79"/><w:sz w:val="44"/><w:szCs w:val="44"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:jc w:val="center"/><w:spacing w:after="200"/></w:pPr><w:rPr><w:rFonts w:ascii="맑은 고딕" w:hAnsi="맑은 고딕" w:eastAsia="맑은 고딕"/><w:color w:val="404040"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="140"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:rFonts w:ascii="맑은 고딕" w:hAnsi="맑은 고딕" w:eastAsia="맑은 고딕"/><w:b/><w:color w:val="1F4E79"/><w:sz w:val="30"/><w:szCs w:val="30"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="100"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:rFonts w:ascii="맑은 고딕" w:hAnsi="맑은 고딕" w:eastAsia="맑은 고딕"/><w:b/><w:color w:val="2F75B5"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="Caption"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:jc w:val="center"/><w:spacing w:after="160"/></w:pPr><w:rPr><w:rFonts w:ascii="맑은 고딕" w:hAnsi="맑은 고딕" w:eastAsia="맑은 고딕"/><w:i/><w:color w:val="595959"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:style>
</w:styles>"""


def slide(n: int) -> Path:
    for path in SLIDE_DIR.glob("*.PNG"):
        if natural_slide_key(path) == n:
            return path
    return SLIDE_DIR / f"slide{n}.PNG"


def write_markdown() -> None:
    lines = [
        "# CARLA 기반 Lane Following 강화학습 연구 보고서",
        "",
        "이 Markdown 파일은 Word 보고서의 편집용 원문 요약입니다. 최종 제출용은 같은 폴더의 `.docx` 파일을 사용하면 됩니다.",
        "",
        "## 핵심 요약",
        "- CARLA, Gymnasium, Stable-Baselines3 기반 lane following 강화학습 파이프라인을 구축했다.",
        "- 정책 입력은 전방 RGB 이미지이며, steering만 제어하고 throttle은 0.35로 고정했다.",
        "- continuous steering과 discrete 11-bin steering, PPO/DDPG/TD3/DQN/A2C 알고리즘을 비교했다.",
        "- 최종 발표자료의 모든 슬라이드 캡처는 `slide_images/`에 저장되어 있으며 Word 보고서 부록에 포함되어 있다.",
    ]
    MD_PATH.write_text("\n".join(lines), encoding="utf-8")


def build_report() -> None:
    b = DocxBuilder()

    b.para("CARLA 기반 Lane Following 강화학습 연구 보고서", style="Title")
    b.para("MDP 문제 정의와 observation/action/algorithm 선택에 따른 학습 및 일반화 성능 비교", style="Subtitle")
    b.para("강화학습개론 최종보고서", align="center", size=13, bold=True, after=180)
    b.para("컴퓨터공학부 202672412 이지훈", align="center", after=60)
    b.para("컴퓨터공학부 202672414 최지욱", align="center", after=240)
    b.para("2026. 06. 17.", align="center")
    b.para(
        "본 보고서는 프로젝트 저장소의 구현 문서, README, 검증 문서, 최종 발표 PPT 내용을 바탕으로 작성하였다. "
        "PPT의 표와 그래프는 이미지 캡처 형태로 본문 및 부록에 포함하였다.",
        align="center",
        size=10,
        color="595959",
        before=420,
    )
    b.page_break()

    b.heading1("요약")
    b.para(
        "본 프로젝트는 CARLA 시뮬레이터에서 자율주행 전체 문제를 직접 다루기보다, 조향 기반 lane following 문제로 범위를 제한하여 "
        "강화학습 설계 요소가 학습 안정성과 일반화 성능에 미치는 영향을 비교하는 것을 목표로 한다. 정책은 전방 RGB 카메라 이미지(84x84)만 "
        "관측하고, 속도나 lateral error, heading error 같은 특권 정보는 reward, termination, metric 계산에만 사용한다. "
        "차량 제어는 steering만 수행하며 throttle은 0.35로 고정하였다."
    )
    b.para(
        "구현은 CARLA Simulator, Gymnasium 환경 래퍼(CarlaLaneFollowingEnv), Stable-Baselines3 학습 알고리즘, 평가 및 시각화 "
        "파이프라인으로 구성된다. 실험 축은 observation 설계(RGB1/RGB4/frame interval/FOV), action space(continuous vs discrete 11-bin), "
        "algorithm(PPO, DDPG, TD3, DQN, A2C), generalization split(seen, unseen weather, unseen route, unseen town)으로 정리하였다. "
        "최종 결과에서는 discrete 11-bin 기반 DQN/PPO가 가장 안정적인 성능을 보였고, DDPG/TD3는 초기 실패 경험이 replay buffer를 지배하면서 "
        "학습이 정체되는 패턴을 보였다. Town11 내부의 날씨 및 경로 변화에는 일정 수준 일반화가 가능했지만, Town12와 같은 새로운 맵에서는 성능이 크게 저하되었다."
    )
    b.heading1("목차")
    for item in [
        "1. 연구 배경 및 목표",
        "2. MDP/POMDP 문제 정의",
        "3. 시스템 구현 구조",
        "4. 학습 및 평가 파이프라인",
        "5. 실험 설계",
        "6. 실험 결과 및 분석",
        "7. 논의, 한계 및 개선 방향",
        "8. 결론",
        "참고문헌",
        "부록 A. 최종 발표자료 슬라이드 전체 캡처",
    ]:
        b.bullet(item)
    b.page_break()

    b.heading1("1. 연구 배경 및 목표")
    b.para(
        "자율주행은 인지, 판단, 제어가 결합된 복합 문제이기 때문에 전체 driving task를 한 번에 강화학습으로 해결하기 어렵다. "
        "본 프로젝트는 문제 범위를 lane following으로 제한하여, 강화학습에서 자주 문제가 되는 observation 구성, action space 표현, "
        "알고리즘 선택, 평가 split 설계를 분리해서 살펴볼 수 있도록 구성하였다."
    )
    b.para(
        "연구의 핵심 목표는 최고 성능 모델 하나를 찾는 것이 아니라, 동일한 CARLA 기반 환경에서 여러 선택지가 학습 안정성, "
        "주행 성공률, 일반화 성능에 어떤 차이를 만드는지 비교 가능한 실험 파이프라인을 구축하고 분석하는 것이다."
    )
    b.table(
        [
            ["연구 질문", "내용"],
            ["Q1", "Observation 설계(RGB1, RGB4, frame interval, FOV)가 학습에 어떤 영향을 주는가?"],
            ["Q2", "Continuous steering과 discrete 11-bin steering 중 어느 방식이 lane following에 더 안정적인가?"],
            ["Q3", "PPO, DDPG, TD3, DQN, A2C 알고리즘은 동일 환경에서 어떤 차이를 보이는가?"],
            ["Q4", "Seen, unseen weather, unseen route, unseen town 조건에서 일반화 성능은 어떻게 달라지는가?"],
        ],
        widths=[1300, 7700],
        caption="연구 질문 정리",
    )

    b.heading1("2. MDP/POMDP 문제 정의")
    b.para(
        "CARLA 내부에는 차량 pose, velocity, map, waypoint, weather 등 완전한 상태가 존재한다. 그러나 정책은 이 전체 상태를 직접 받지 않고 "
        "전방 RGB 카메라 이미지만 관측하므로, 실제 학습 문제는 observation-based MDP 또는 POMDP에 가깝다. 이 설계는 실제 자율주행 perception 문제와 "
        "유사한 제약을 주면서도, reward와 종료 판정에는 시뮬레이터에서 계산 가능한 정확한 route metric을 사용할 수 있게 한다."
    )
    b.table(
        [
            ["구성 요소", "프로젝트 정의"],
            ["State", "CARLA 내부 차량 pose, velocity, map, route, weather 등. 정책 입력으로 직접 제공하지 않음."],
            ["Observation", "전방 RGB camera image, 84x84, uint8. RGB1 또는 RGB4 frame stack을 사용."],
            ["Action", "Steering only. throttle=0.35, brake=0. Continuous는 [-0.5, 0.5], discrete는 11-bin."],
            ["Transition", "CARLA simulator dynamics, synchronous stepping, route waypoint 진행."],
            ["Reward", "base reward에서 lateral error, heading error, steering 변화량을 감점하고 terminal bonus/penalty를 더함."],
            ["Termination", "collision, lane departure, wrong heading, route completion, timeout, stuck 조건."],
        ],
        widths=[1700, 7300],
        caption="MDP/POMDP 구성 요소",
    )
    b.para("Reward는 다음 형태로 구현되었다. lateral error와 heading error는 각각 차선 중심 및 route 방향에서 벗어난 정도를 나타내며, steering smoothness 항은 조향 급변을 억제한다.")
    b.para(
        "r_t = base_reward - alpha_lateral * normalized_lateral_error - beta_heading * normalized_heading_error - gamma_smooth * |steer_t - steer_{t-1}| + terminal_reward",
        font="Consolas",
        size=9.5,
    )
    b.table(
        [
            ["항목", "기본값 또는 조건"],
            ["base_reward", "1.0"],
            ["alpha_lateral / beta_heading / gamma_smooth", "1.0 / 0.5 / 1.0"],
            ["lane departure", "abs(lateral_error) > 0.3 * lane_width"],
            ["wrong heading", "abs(heading_error) > pi/2"],
            ["success", "route_completion >= 0.95"],
            ["terminal reward", "collision/wrong heading: -10, lane departure: -50, success: +10"],
        ],
        widths=[2700, 6300],
        caption="보상 및 종료 조건의 주요 설정",
    )

    b.heading1("3. 시스템 구현 구조")
    b.para(
        "전체 시스템은 CARLA Simulator가 물리, 센서, 날씨, route waypoint를 제공하고, CarlaLaneFollowingEnv가 이를 Gymnasium의 reset/step 인터페이스로 "
        "변환하는 구조이다. Stable-Baselines3 에이전트는 observation을 받아 steering action을 출력하며, 학습 결과는 checkpoint, TensorBoard log, "
        "evaluation CSV, learning curve, video 형태로 저장된다."
    )
    b.add_image(slide(6), width_in=6.2, caption="그림 1. 전체 구현 구조: CARLA, Gymnasium Env, SB3 Agent, Outputs")
    b.para(
        "핵심 모듈은 carla_env/env.py, route_manager.py, sensors.py, reward.py, termination.py로 나뉜다. RouteManager는 target route waypoint를 기준으로 "
        "lateral error, heading error, route completion을 계산한다. 이 값들은 policy input으로 들어가지 않고 reward, termination, logging metric에만 사용된다. "
        "이렇게 설계하면 차량이 차선을 벗어났을 때 CARLA의 nearest lane이 반대 차선으로 바뀌어 reward 기준이 흔들리는 문제를 줄일 수 있다."
    )
    b.add_image(slide(7), width_in=6.2, caption="그림 2. 환경 내부 모듈 구조와 reward/metric 흐름")
    b.heading2("3.1 Spawn Point와 Hero Anchor")
    b.para(
        "Town11, Town12처럼 큰 맵에서는 CARLA가 hero vehicle 주변 타일을 우선 로드하는 특성이 있어, 단순 random spawn만 적용하면 route 구간이 안정적으로 "
        "로드되지 않는 문제가 생길 수 있다. 프로젝트에서는 spawn_config.json을 생성하고, spawn point별 hero anchor를 매핑하여 매 에피소드 random spawn을 유지하면서도 "
        "필요한 map tile이 로드되도록 구성하였다. 이 설계는 특정 시작 위치 과적합을 줄이고 reset 안정성을 높이는 데 기여한다."
    )
    b.add_image(slide(8), width_in=6.2, caption="그림 3. Random spawn과 hero anchor 기반 map streaming 안정화 구조")

    b.heading1("4. 학습 및 평가 파이프라인")
    b.para(
        "학습은 CARLA 서버 실행, Town 로드 및 hero anchor 유지, experiment config 선택, 알고리즘별 train script 실행, checkpoint 저장의 순서로 진행된다. "
        "CARLA crash나 connection issue로 학습이 중간에 끊기는 경우를 고려해 checkpoint 기반 resume 흐름도 포함하였다."
    )
    b.table(
        [
            ["구분", "파일 또는 산출물"],
            ["PPO continuous", "train/train_ppo_continuous.py"],
            ["PPO discrete", "train/train_ppo_discrete.py"],
            ["DDPG / TD3", "train/train_ddpg.py, train/train_td3.py"],
            ["DQN / A2C", "train/train_dqn.py, train/train_a2c_discrete.py"],
            ["저장 경로", "results/checkpoints/{continuous, discrete}/TIMESTAMP/"],
            ["주요 저장 파일", "checkpoint_XXXXX_steps.zip, final.zip, config.yaml, training_state.json"],
        ],
        widths=[2600, 6400],
        caption="학습 파이프라인 구성",
    )
    b.add_image(slide(9), width_in=6.2, caption="그림 4. 학습 루틴: CARLA 실행부터 checkpoint 저장까지")
    b.para(
        "평가는 단일 모델 평가와 checkpoint별 학습 곡선 평가로 나뉜다. evaluate.py는 모델을 지정된 split에서 여러 episode 실행하여 CSV를 생성하고, "
        "evaluate_checkpoints.py는 checkpoint 시퀀스를 평가해 학습 진행에 따른 성능 변화를 기록한다. 이후 plot_results.py와 plot_learning_curves.py로 결과를 시각화한다."
    )
    b.table(
        [
            ["평가 split", "정의"],
            ["Seen", "Town11, train route, training weather"],
            ["Unseen Weather", "Town11, train route, WetNoon"],
            ["Unseen Route", "Town11, unseen route"],
            ["Unseen Town", "Town12, eval route"],
        ],
        widths=[2600, 6400],
        caption="일반화 평가 split",
    )
    b.add_image(slide(10), width_in=6.2, caption="그림 5. 평가 및 시각화 루틴")

    b.heading1("5. 실험 설계")
    b.para(
        "저장소에는 observation, FOV, action space, algorithm 비교를 위한 13개 experiment config가 구성되어 있다. 최종 발표 결과표와 heatmap은 이 중 최종 학습 및 "
        "평가가 정리된 핵심 조건을 중심으로 제시되며, 본 보고서에서는 설계 전체와 발표 결과를 함께 정리한다."
    )
    b.table(
        [
            ["그룹", "Experiment ID", "Algorithm", "Action", "Observation/FOV", "목적"],
            ["Observation/FOV", "O1_PPO_rgb1_cont", "PPO", "continuous", "RGB1, FOV90", "continuous PPO baseline"],
            ["Observation/FOV", "O2_PPO_rgb4_cont", "PPO", "continuous", "RGB4, FOV90", "frame stack 영향"],
            ["Observation/FOV", "O3_PPO_rgb4int_cont", "PPO", "continuous", "RGB4 interval=3, FOV90", "interval frame stack 영향"],
            ["Observation/FOV", "O4_PPO_rgb4_cont_fov70", "PPO", "continuous", "RGB4, FOV70", "좁은 FOV 영향"],
            ["Observation/FOV", "O5_PPO_rgb4_cont_fov110", "PPO", "continuous", "RGB4, FOV110", "넓은 FOV 영향"],
            ["Continuous algo", "B0_DDPG_rgb1_cont", "DDPG", "continuous", "RGB1, FOV90", "DDPG baseline"],
            ["Continuous algo", "C1_DDPG_rgb4_cont", "DDPG", "continuous", "RGB4, FOV90", "DDPG + RGB4"],
            ["Continuous algo", "C2_TD3_rgb4_cont", "TD3", "continuous", "RGB4, FOV90", "TD3 비교"],
            ["Continuous algo", "C3_PPO_rgb4_cont", "PPO", "continuous", "RGB4, FOV90", "algorithm 비교 기준"],
            ["Discrete algo", "D0_PPO_rgb1_disc11", "PPO", "discrete 11-bin", "RGB1, FOV90", "discrete PPO baseline"],
            ["Discrete algo", "D1_DQN_rgb4_disc11", "DQN", "discrete 11-bin", "RGB4, FOV90", "DQN 비교"],
            ["Discrete algo", "D2_A2C_rgb4_disc11", "A2C", "discrete 11-bin", "RGB4, FOV90", "A2C 비교"],
            ["Discrete algo", "D3_PPO_rgb4_disc11", "PPO", "discrete 11-bin", "RGB4, FOV90", "discrete PPO RGB4"],
        ],
        widths=[1000, 2200, 1000, 1400, 1600, 2100],
        caption="저장소 기준 전체 experiment config 설계",
    )
    b.add_image(slide(11), width_in=6.2, caption="그림 6. 발표자료의 Observation/FOV ablation 설계")
    b.add_image(slide(12), width_in=6.2, caption="그림 7. 발표자료의 Algorithm/Action 비교 설계")
    b.add_image(slide(13), width_in=6.2, caption="그림 8. 실험 그룹별 목적")

    b.heading1("6. 실험 결과 및 분석")
    b.heading2("6.1 학습 곡선과 운영 결과")
    b.para(
        "학습 곡선에서는 200K training steps 기준으로 대부분의 PPO 또는 discrete 계열 모델에서 평균 episode reward가 증가하는 경향이 나타났다. "
        "반면 DDPG와 TD3는 낮은 보상에 머물러 수렴에 실패했다. CARLA 기반 학습은 simulator crash와 connection issue가 빈번하므로, "
        "중간 checkpoint에서 resume하여 이어서 학습하는 운영 장치가 중요했다."
    )
    b.add_image(slide(14), width_in=6.2, caption="그림 9. 200K steps 기준 모델별 학습 곡선과 resume 운영")
    b.para(
        "하이퍼파라미터는 grid search를 광범위하게 수행하기보다, SB3 기본값과 공정 비교를 우선하고 실패가 명확한 경우에만 제한적으로 조정하였다. "
        "예를 들어 평균 reward 붕괴에는 ent_coef 감소, PPO policy update 불안정에는 target_kl 추가, 학습 진동에는 learning_rate와 n_steps 조정이 적용되었다."
    )
    b.add_image(slide(15), width_in=6.2, caption="그림 10. 하이퍼파라미터 조정 원칙과 시행착오")

    b.heading2("6.2 Observation/FOV 결과")
    b.para(
        "Observation/FOV 결과표에서는 RGB4 FOV110 조건이 episode length 5000, route completion 100.0, success 5/5로 가장 높은 수치를 보였다. "
        "RGB4 FOV90은 route completion 86.5, RGB1 continuous는 69.7, FOV70은 62.0으로 정리되어, 좁은 시야각은 lane curvature와 도로 방향을 조기에 "
        "파악하는 데 불리할 수 있음을 시사한다. 다만 4-frame stack이 항상 유리하다고 단정하기는 어렵다. 입력 채널 수가 증가하면 policy가 처리해야 할 "
        "시각 정보가 늘어나 학습 난도가 높아질 수 있기 때문이다."
    )
    b.add_image(slide(17), width_in=6.2, caption="그림 11. Observation/FOV 결과표 원본 캡처")

    b.heading2("6.3 Algorithm/Action 결과")
    b.para(
        "Algorithm/Action 비교에서는 discrete 11-bin 기반 DQN과 PPO가 가장 안정적인 성능을 보였다. D1_DQN_rgb4_disc11과 D3_PPO_rgb4_disc11은 "
        "episode length 5000, route completion 100.0, success 5/5, termination 0으로 정리되었다. 반면 C1_DDPG_rgb4_cont와 C2_TD3_rgb4_cont는 "
        "train reward -37, episode length 18, route completion 0.1, success 0/5 수준으로 거의 학습되지 않았다. 이는 고정 속도 lane following에서 "
        "조향 선택지를 11개로 제한한 discrete action space가 continuous action보다 탐색 안정성 측면에서 유리했음을 보여준다."
    )
    b.add_image(slide(18), width_in=6.2, caption="그림 12. Algorithm/Action 결과표 원본 캡처")
    b.para(
        "DDPG와 TD3 실패는 off-policy actor-critic 구조에서 초기 실패 경험이 replay buffer를 지배하는 악순환으로 해석할 수 있다. 초기 탐험이 대부분 "
        "lane departure나 짧은 episode로 끝나면, buffer는 실패 데이터에 편향되고 Q-function은 비효율적인 정책을 강화하게 된다. 반대로 DQN은 discrete action의 "
        "유한한 선택지가 탐색 범위를 제한하며 암묵적 regularization 효과를 제공했고, epsilon-greedy 탐험만으로도 의미 있는 성공 경험을 조기에 확보할 수 있었다."
    )
    b.add_image(slide(16), width_in=6.2, caption="그림 13. DDPG/TD3 실패와 DQN 성공에 대한 분석")

    b.heading2("6.4 일반화 평가")
    b.para(
        "일반화 heatmap에서는 seen, unseen weather, unseen route, unseen town의 네 split에 대해 episode length, reward, route completion을 비교하였다. "
        "DQN RGB4 discrete와 PPO RGB4 discrete는 seen, unseen weather, unseen route에서 episode length와 route completion이 높게 유지되어 동일 town 내부의 "
        "날씨 및 경로 변화에는 비교적 강한 모습을 보였다. PPO RGB4 FOV110 역시 seen과 unseen weather에서는 강했으나 unseen route에서는 완만한 성능 저하가 관찰된다."
    )
    b.para(
        "반면 unseen town(Town12)에서는 대부분의 모델이 급격히 성능이 떨어졌다. 이는 정책이 lane center 유지 행동 자체는 학습했지만, 새로운 맵의 도로 구조와 "
        "레이아웃까지 일반화하는 능력은 충분하지 않았음을 의미한다. 따라서 향후에는 더 다양한 town과 route randomization, domain randomization, curriculum learning이 필요하다."
    )
    b.add_image(slide(19), width_in=6.2, caption="그림 14. Generalization heatmap 원본 캡처")
    b.add_image(slide(20), width_in=6.2, caption="그림 15. 실험 그룹별 결과 분석 요약")

    b.heading2("6.5 정성 분석")
    b.para(
        "정성 분석은 early training과 trained model의 주행 영상을 비교하는 방식으로 설계되었다. 초기 정책은 oscillation, lane departure, wrong heading이 자주 나타나지만, "
        "학습된 모델은 lane center 유지와 smoother steering을 보이는 것이 목표 분석 포인트다. 최종 발표자료에는 영상 삽입 영역이 남아 있으며, Word 보고서에는 해당 슬라이드 캡처를 부록에 포함하였다."
    )
    b.add_image(slide(21), width_in=6.2, caption="그림 16. Early training vs trained model 정성 분석 슬라이드")
    b.add_image(slide(22), width_in=6.2, caption="그림 17. Discrete model vs continuous model 정성 분석 슬라이드")

    b.heading1("7. 논의, 한계 및 개선 방향")
    b.heading2("7.1 주요 논의")
    b.para(
        "첫째, RGB4 frame stack은 시간 정보를 제공하지만 항상 성능 향상으로 이어지지는 않았다. 시각 입력 차원이 증가하면 policy의 학습 부담도 함께 증가하기 때문에, "
        "충분한 학습량과 안정적인 optimizer 설정이 동반되어야 한다. 둘째, continuous action은 조향을 세밀하게 표현할 수 있지만 탐색 공간이 넓어 초기 실패가 누적되기 쉽다. "
        "특히 DDPG/TD3처럼 replay buffer에 의존하는 off-policy 방법은 pixel observation과 sparse failure 환경에서 초기 데이터 편향에 민감했다. 셋째, discrete 11-bin action은 "
        "표현력은 제한되지만 고정 속도 lane following 문제에서는 오히려 안정적인 탐색과 학습을 가능하게 했다."
    )
    b.heading2("7.2 한계")
    for item in [
        "최종 결과는 제한된 episode 수와 특정 CARLA town/route 설정에 기반하므로 통계적 신뢰구간이 충분하지 않다.",
        "정책 입력은 RGB 84x84에 한정되어 있어, semantic segmentation, depth, vehicle state 등을 함께 쓰는 모델과 직접 비교하지 않았다.",
        "Town12 일반화 성능이 낮아, 현재 모델은 새로운 맵 레이아웃에 대한 robust policy라고 보기는 어렵다.",
        "모든 hyperparameter 조합을 grid search하지 않았기 때문에, DDPG/TD3 실패가 알고리즘 자체의 한계인지 튜닝 부족인지 완전히 분리하기 어렵다.",
        "발표자료의 일부 정성 분석 슬라이드는 영상 삽입용 placeholder 형태이므로, 최종 제출 전 실제 주행 프레임 또는 GIF를 추가하면 보고서 설득력이 더 높아진다.",
    ]:
        b.bullet(item)
    b.heading2("7.3 개선 방향")
    for item in [
        "Town11/Town12 외 추가 town과 route randomization을 도입해 map generalization을 강화한다.",
        "Continuous action 계열에는 action scaling, exploration noise, replay buffer warm-up, curriculum learning을 적용한다.",
        "RGB 외 semantic/depth observation 또는 recurrent policy를 추가해 곡선/교차로 대응력을 높인다.",
        "평가 episode 수를 늘리고 seed별 반복 실험을 수행해 결과의 통계적 안정성을 확인한다.",
        "정성 분석 영상에서 성공/실패 case를 같은 기준으로 캡처해 표와 학습 곡선의 해석을 보강한다.",
    ]:
        b.bullet(item)

    b.heading1("8. 결론")
    b.para(
        "본 프로젝트는 CARLA, Gymnasium, Stable-Baselines3를 연결한 lane following 강화학습 파이프라인을 구축하고, observation, action space, algorithm, "
        "generalization이라는 네 축에서 실험을 설계 및 수행하였다. 실험 결과 discrete 11-bin 조향을 사용하는 DQN과 PPO가 가장 안정적으로 route completion과 success를 "
        "달성했으며, continuous PPO도 일부 조건에서 학습에 성공했다. 반면 DDPG와 TD3는 pixel observation 기반 lane following에서 초기 실패 경험과 replay buffer 편향에 취약한 모습을 보였다."
    )
    b.para(
        "일반화 측면에서는 같은 Town11 내부의 날씨와 route 변화에는 일정 수준 대응했지만, 새로운 Town12에서는 성능이 크게 하락했다. 따라서 현재 모델은 lane keeping 행동 자체는 "
        "학습했으나, 새로운 도로 구조와 맵 레이아웃에 대한 일반화는 추가 연구가 필요한 단계라고 볼 수 있다. 향후에는 더 다양한 route/town randomization, observation 확장, "
        "continuous action 안정화, 반복 평가를 통해 강건한 자율주행 강화학습 환경으로 발전시킬 수 있다."
    )

    b.heading1("참고문헌")
    for ref in [
        "CARLA Simulator 0.9.14 documentation and Python API.",
        "Stable-Baselines3, https://github.com/DLR-RM/stable-baselines3",
        "Gymnasium reinforcement learning environment API.",
        "cjy1992/gym-carla, https://github.com/cjy1992/gym-carla",
        "bitsauce/Carla-ppo, https://github.com/bitsauce/Carla-ppo",
        "janwithb/carla-gym-wrapper, https://github.com/janwithb/carla-gym-wrapper",
        "프로젝트 저장소 README.md, VERIFICATION.md, docs/mdp.md, docs/continuous_action_diagnostics.md",
    ]:
        b.bullet(ref)

    b.page_break()
    b.heading1("부록 A. 최종 발표자료 슬라이드 전체 캡처")
    b.para(
        "이 부록에는 최종 발표 PPT 23장 전체를 PNG로 내보낸 이미지를 순서대로 삽입하였다. 따라서 PPT에 포함된 모든 도식, 그래프, heatmap, 결과표, "
        "placeholder 표/그림 영역이 Word 보고서 안에 원본 배치 그대로 보존된다."
    )
    for path in sorted(SLIDE_DIR.glob("*.PNG"), key=natural_slide_key):
        n = natural_slide_key(path)
        b.add_image(path, width_in=5.8, caption=f"부록 그림 A-{n:02d}. 최종 발표자료 슬라이드 {n} 캡처")
        if n in {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}:
            b.page_break()

    b.save(DOCX_PATH)
    write_markdown()
    print(DOCX_PATH)
    print(MD_PATH)


if __name__ == "__main__":
    build_report()
