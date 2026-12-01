import importlib
import io
import json
import zipfile
from pathlib import Path

import pytest
from pypdf import PdfWriter

from public_spending.analysis.tables import digest


# Inclui a pasta scripts no caminho de importação para que o teste possa chamar o extrator
# diretamente.
@pytest.fixture
def extractor(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    return importlib.import_module("extract_document_text")


# Monta um pacote de revisão com inventário, hashes e vínculos de evidência controlados pelo
# teste.
@pytest.fixture
def directed_packet(tmp_path):
    packet = tmp_path / "packet"
    packet.mkdir()
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    content = io.BytesIO()
    writer.write(content)
    nested = io.BytesIO()
    with zipfile.ZipFile(nested, "w") as archive:
        archive.writestr("../../unexpected.pdf", content.getvalue())
    original = tmp_path / "original.zip"
    with zipfile.ZipFile(original, "w") as archive:
        archive.writestr("nested.zip", nested.getvalue())
    values = {
        "policy.json": {},
        "observations.json": {
            "t": {"pncp_control": "control1"},
            "r": {"pncp_control": "control2"},
        },
        "evaluation_cases.json": [
            {
                "pair_id": "p",
                "target_observation_id": "t",
                "reference_observation_id": "r",
            }
        ],
        "development_cases.json": [],
        "documents.json": [
            {
                "pncp_control": "control1",
                "document_sequence": "1",
                "path": str(original),
                "sha256": digest(original),
                "source_url": "https://example.gov/document",
            }
        ],
    }
    for name, value in values.items():
        (packet / name).write_text(json.dumps(value))
    (packet / "packet_manifest.json").write_text(
        json.dumps({"outputs_sha256": {name: digest(packet / name) for name in values}})
    )
    plan = tmp_path / "plan.json"
    plan.write_text(
        json.dumps(
            [
                {
                    "sha256": digest(original),
                    "pair_ids": ["p"],
                    "missing_dimensions": ["product"],
                    "reason": "Conferir apresentação ainda não demonstrada nos estruturados.",
                }
            ]
        )
    )
    return packet, plan


# Verifica a localização do PDF e da página mesmo quando o nome interno do ZIP parece um caminho.
def test_nested_pdf_keeps_container_and_page_without_using_member_path(
    extractor, directed_packet, tmp_path
):
    packet, plan = directed_packet
    result = extractor.extract(packet, tmp_path / "output", plan)
    directory = Path(result["directory"])
    index = json.loads((directory / "index.json").read_text())
    assert index[0]["pdfs"][0]["member"] == "nested.zip!../../unexpected.pdf"
    pdfs = json.loads((directory / "pdfs.json").read_text())
    assert pdfs[0]["state"] == "no_extractable_text"
    assert pdfs[0]["pages"] == 1
    assert Path(pdfs[0]["pdf_path"]).parent == directory / "objects"
    assert not (tmp_path / "unexpected.pdf").exists()


# Exercita as rejeições quando falta uma lacuna documental ou o par informado não está no pacote.
def test_plan_requires_substantive_gap_and_pair_link(
    extractor, directed_packet, tmp_path
):
    packet, plan = directed_packet
    rows = json.loads(plan.read_text())
    rows[0]["reason"] = ""
    plan.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match="Plano dirigido"):
        extractor.extract(packet, tmp_path / "output", plan)
    rows[0]["reason"] = "Especificação pendente"
    rows[0]["sha256"] = "not-in-packet"
    plan.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match="fora do pacote"):
        extractor.extract(packet, tmp_path / "output", plan)


# Muda os bytes do documento após montar o pacote para simular alteração da fonte.
def test_changed_original_is_not_read_as_valid_evidence(
    extractor, directed_packet, tmp_path
):
    packet, plan = directed_packet
    doc = json.loads((packet / "documents.json").read_text())[0]
    Path(doc["path"]).write_bytes(b"changed")
    with pytest.raises(ValueError, match="Original alterado"):
        extractor.extract(packet, tmp_path / "output", plan)


# O limite deve valer também para um ZIP lido de dentro de outro ZIP.
def test_nested_zip_obeys_decompression_limit(extractor, monkeypatch):
    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        archive.writestr("large.pdf", b"x" * 64)
    monkeypatch.setattr(extractor, "LIMIT", 32)
    with zipfile.ZipFile(content) as archive, pytest.raises(ValueError, match="limite"):
        extractor.zip_pdfs(archive)
