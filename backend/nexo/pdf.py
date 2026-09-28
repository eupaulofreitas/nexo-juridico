"""Render an explicitly non-official STJ information sheet in memory."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from .application import DecisionExportSnapshot

NOTICE = (
    "Documento gerado pelo Nexo Jurídico a partir de dados oficiais do Superior Tribunal "
    "de Justiça. Não constitui cópia oficial do inteiro teor do acórdão."
)


class ReportLabDecisionPdfRenderer:
    def __init__(self) -> None:
        font_dir = Path(reportlab.__file__).parent / "fonts"
        if "NexoVera" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("NexoVera", str(font_dir / "Vera.ttf")))
            pdfmetrics.registerFont(TTFont("NexoVeraBold", str(font_dir / "VeraBd.ttf")))
            pdfmetrics.registerFontFamily("NexoVera", normal="NexoVera", bold="NexoVeraBold")

    @staticmethod
    def _safe(value: str) -> str:
        cleaned = "".join(char if char in "\n\t" or ord(char) >= 32 else " " for char in value)
        return escape(cleaned).replace("\n", "<br/>")

    def render(self, snapshot: DecisionExportSnapshot, generated_at: str) -> bytes:
        decision, details = snapshot.decision, snapshot.details
        stream = BytesIO()
        document = SimpleDocTemplate(
            stream, pagesize=A4, leftMargin=52, rightMargin=52,
            topMargin=50, bottomMargin=52, title="Informações da decisão — Nexo Jurídico",
            author="Nexo Jurídico",
        )
        title = ParagraphStyle("title", fontName="NexoVeraBold", fontSize=16,
                               leading=21, textColor=colors.HexColor("#183239"), spaceAfter=8)
        subtitle = ParagraphStyle("subtitle", fontName="NexoVeraBold", fontSize=9,
                                  leading=14, textColor=colors.HexColor("#40616A"), spaceBefore=17,
                                  spaceAfter=7)
        body = ParagraphStyle("body", fontName="NexoVera", fontSize=9, leading=14,
                              textColor=colors.HexColor("#17272B"), spaceAfter=8,
                              splitLongWords=True)
        notice_style = ParagraphStyle("notice", parent=body, fontName="NexoVeraBold",
                                      backColor=colors.HexColor("#EDF3F2"), borderPadding=12,
                                      spaceBefore=13, spaceAfter=15)
        story = [
            Paragraph("NEXO JURÍDICO", subtitle),
            Paragraph("INFORMAÇÕES DA DECISÃO", title),
            Paragraph("Superior Tribunal de Justiça", body),
            Paragraph(self._safe(NOTICE), notice_style),
            HRFlowable(width="100%", thickness=0.7, color=colors.HexColor("#B8C8C8")),
        ]

        def field(label: str, value: str | None) -> None:
            if value:
                story.append(Paragraph(
                    f"<b>{self._safe(label)}:</b> {self._safe(value)}", body
                ))

        def section(label: str, values: tuple[tuple[str, str | None], ...]) -> None:
            if any(value for _, value in values):
                story.append(Paragraph(label, subtitle))
                for name, value in values:
                    field(name, value)

        section("IDENTIFICAÇÃO", (
            ("ID oficial", decision.official_identifier),
            ("Número do processo", decision.process_number),
            ("Número de registro", details.get("numeroRegistro")),
            ("Sigla da classe", details.get("siglaClasse")),
            ("Descrição da classe", details.get("descricaoClasse") or decision.case_class),
            ("Tipo de decisão", decision.decision_type),
        ))
        section("JULGAMENTO", (
            ("Órgão julgador", decision.chamber),
            ("Ministro relator", decision.rapporteur),
            ("Data do julgamento", decision.judgment_date),
            ("Data da publicação", decision.publication_date),
        ))
        section("EMENTA", (("Ementa", decision.summary),))
        section("DECISÃO", (("Decisão", details.get("decisao")),))
        section("INFORMAÇÕES COMPLEMENTARES", (
            ("Jurisprudência citada", details.get("jurisprudenciaCitada")),
            ("Notas", details.get("notas")),
            ("Informações complementares", details.get("informacoesComplementares")),
            ("Tese jurídica", details.get("teseJuridica")),
            ("Tema", details.get("tema")),
            ("Referências legislativas", details.get("referenciasLegislativas")),
            ("Acórdãos similares", details.get("acordaosSimilares")),
        ))
        section("PROVENIÊNCIA", (
            ("Tribunal", "Superior Tribunal de Justiça"),
            ("ID oficial da decisão", decision.official_identifier),
            ("URL oficial do arquivo de origem", decision.official_url),
            ("Dados recuperados em", decision.retrieved_at),
            ("PDF gerado em", generated_at),
        ))
        story.extend((Spacer(1, 10), Paragraph("AVISO", subtitle),
                      Paragraph(self._safe(NOTICE), body)))

        def footer(canvas, doc) -> None:
            canvas.saveState()
            canvas.setFont("NexoVera", 7)
            canvas.setFillColor(colors.HexColor("#617478"))
            canvas.drawString(52, 29, "Nexo Jurídico · informações derivadas dos Dados Abertos do STJ")
            canvas.drawRightString(A4[0] - 52, 29, str(doc.page))
            canvas.restoreState()

        document.build(story, onFirstPage=footer, onLaterPages=footer)
        return stream.getvalue()
