#!/usr/bin/env python3
"""
auditor_receita_croche.py (v2.1)
--------------------------------
Camada de Validação Matemática (Nível 1) e Integração com Catálogo de Fios BR.

Funcionalidades:
- Interpreta e audita receitas em Padrão US/CYC (sc, hdc, dc, tr, dtr, sl st, inc, dec, ch, sk)
  e Padrão Brasileiro (pb, mpa, pa, pad, pat, pbx, aum, dim, corr, pule).
- Valida contagem produzida vs. declarada, compatibilidade com a carreira anterior e pureza de notação.
- Lê diretamente o arquivo `catalogo_fios_br.json` para:
  * Buscar fios por ID ou nome.
  * Calcular novelos, peso e metragem com margem de segurança para cada apresentação do fio.
  * Validar compatibilidade entre fio e agulha (incluindo modo amigurumi).
  * Sugerir fios equivalentes (por lista direta ou tolerância de ±15% no Tex).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# Mapeamento de pontos: sigla_normalizada -> (consome_base, produz_pontos)
STITCH_RULES: Dict[str, Tuple[int, int]] = {
    # --- Padrão Brasileiro (PT-BR) ---
    # Pontos básicos (consome 1, produz 1)
    "pb": (1, 1),
    "mpa": (1, 1),
    "pa": (1, 1),
    "pad": (1, 1),
    "pat": (1, 1),
    "pbx": (1, 1),
    "pt": (1, 1),
    "pts": (1, 1),
    "ponto": (1, 1),
    "pontos": (1, 1),
    # Aumentos (consome 1, produz 2 ou 3)
    "aum": (1, 2),
    "aum-pb": (1, 2),
    "aum-mpa": (1, 2),
    "aum-pa": (1, 2),
    "aumt": (1, 3),
    "aum-triplo": (1, 3),
    # Diminuições (consome 2 ou 3, produz 1)
    "dim": (2, 1),
    "dim-pb": (2, 1),
    "dim-mpa": (2, 1),
    "dim-pa": (2, 1),
    "dimt": (3, 1),
    "dim-tripla": (3, 1),
    # Correntinhas (consome 0, produz 1)
    "corr": (0, 1),
    "correntinha": (0, 1),
    "correntinhas": (0, 1),
    # Pontos pulados (consome 1, produz 0)
    "pule": (1, 0),
    "pular": (1, 0),
    "pul": (1, 0),
    # --- Padrão Americano (US / CYC) ---
    # Pontos básicos (consome 1, produz 1)
    "sc": (1, 1),
    "hdc": (1, 1),
    "dc": (1, 1),
    "tr": (1, 1),
    "dtr": (1, 1),
    "slst": (1, 1),
    "st": (1, 1),
    "sts": (1, 1),
    "stitch": (1, 1),
    "stitches": (1, 1),
    # Aumentos (consome 1, produz 2 ou 3)
    "inc": (1, 2),
    "inc-sc": (1, 2),
    "inc-hdc": (1, 2),
    "inc-dc": (1, 2),
    "inc3": (1, 3),
    "inc-3": (1, 3),
    # Diminuições (consome 2 ou 3, produz 1)
    "dec": (2, 1),
    "inv-dec": (2, 1),
    "dec-sc": (2, 1),
    "dec-hdc": (2, 1),
    "dec-dc": (2, 1),
    "sc2tog": (2, 1),
    "hdc2tog": (2, 1),
    "dc2tog": (2, 1),
    "tr2tog": (2, 1),
    "dec3": (3, 1),
    "sc3tog": (3, 1),
    "hdc3tog": (3, 1),
    "dc3tog": (3, 1),
    # Correntinhas (consome 0, produz 1)
    "ch": (0, 1),
    "chs": (0, 1),
    "chain": (0, 1),
    "chains": (0, 1),
    # Pontos pulados (consome 1, produz 0)
    "sk": (1, 0),
    "skip": (1, 0),
}

BR_STITCHES = {
    "pb", "mpa", "pa", "pad", "pat", "pbx",
    "aum", "aum-pb", "aum-mpa", "aum-pa", "aumt", "aum-triplo",
    "dim", "dim-pb", "dim-mpa", "dim-pa", "dimt", "dim-tripla",
    "corr", "correntinha", "correntinhas", "pule", "pular", "pul",
}

US_STITCHES = {
    "sc", "hdc", "dc", "tr", "dtr", "slst",
    "inc", "inc-sc", "inc-hdc", "inc-dc", "inc3", "inc-3",
    "dec", "inv-dec", "dec-sc", "dec-hdc", "dec-dc",
    "sc2tog", "hdc2tog", "dc2tog", "tr2tog",
    "dec3", "sc3tog", "hdc3tog", "dc3tog",
    "ch", "chs", "chain", "chains", "sk", "skip",
}

IGNORED_MODIFIERS = [
    r"\bin\s+blo\b",
    r"\bin\s+flo\b",
    r"\bblo\b",
    r"\bflo\b",
    r"\b(?:in\s+)?back\s+loop\s+only\b",
    r"\b(?:in\s+)?front\s+loop\s+only\b",
    r"\bal[cç]a\s+de\s+tr[aá]s\b",
    r"\bal[cç]a\s+da\s+frente\b",
    r"\bna\s+al[cç]a\s+de\s+tr[aá]s\b",
    r"\bna\s+al[cç]a\s+da\s+frente\b",
    r"\b(?:at|af)\b",
    r"\bem\s+espiral\b",
    r"\b(?:in\s+)?continuous\s+rounds?\b",
    r"\bin\s+spiral\b",
    r"\bcarreira\s+fechada\b",
    r"\bfeche\s+com\s+(?:1\s+)?pbx\b",
    r"\bfechar\s+com\s+(?:1\s+)?pbx\b",
    r"\bjoin\s+with\s+(?:a\s+|1\s+)?sl\s*st\b",
    r"\bsl\s*st\s+to\s+join\b",
    r"\bsubir\s+\d+\s+corr(?:entinha)?s?\b",
    r"\b\d+\s+corr(?:entinha)?s?\s+para\s+subir\b",
    r"\bch\s+\d+\s+to\s+turn\b",
    r"\bch\s+\d+\s*,?\s*turn\b",
    r"\bvirar\s+o\s+trabalho\b",
    r"\bvire\b",
    r"\bturn(?:\s+work)?\b",
]


@dataclass
class RowAuditResult:
    label: str
    row_numbers: List[int]
    raw_instruction: str
    declared_total: Optional[int]
    consumed_base: int
    produced_stitches: int
    expected_base: Optional[int]
    is_magic_ring: bool = False
    is_foundation_chain: bool = False
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


@dataclass
class RecipeAuditReport:
    rows: List[RowAuditResult]
    valid: bool
    validation_level: str
    summary: str

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "validation_level": self.validation_level,
            "summary": self.summary,
            "total_rows_checked": len(self.rows),
            "errors_count": sum(len(r.errors) for r in self.rows),
            "warnings_count": sum(len(r.warnings) for r in self.rows),
            "rows": [
                {
                    "label": r.label,
                    "declared_total": r.declared_total,
                    "consumed_base": r.consumed_base,
                    "produced_stitches": r.produced_stitches,
                    "expected_base": r.expected_base,
                    "ok": r.ok,
                    "errors": r.errors,
                    "warnings": r.warnings,
                }
                for r in self.rows
            ],
        }


class CatalogoFios:
    """Camada de consulta e validação técnica sobre o `catalogo_fios_br.json`."""

    def __init__(self, caminho: Path | str = "catalogo_fios_br.json") -> None:
        self.caminho = Path(caminho)
        if not self.caminho.exists():
            raise FileNotFoundError(f"Catálogo de fios não encontrado em: {self.caminho}")
        with self.caminho.open("r", encoding="utf-8") as fp:
            data = json.load(fp)
        self.metadata: Dict[str, Any] = data.get("metadata", {})
        self.fios: List[Dict[str, Any]] = data.get("fios", [])
        self._por_id: Dict[str, Dict[str, Any]] = {f["id"]: f for f in self.fios}

    @staticmethod
    def _normalizar(texto: str) -> str:
        sem_acento = "".join(
            ch for ch in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(ch)
        )
        return sem_acento.strip().lower()

    @staticmethod
    def _parse_faixa_agulha(raw: Any) -> Dict[str, Optional[float]]:
        if isinstance(raw, dict):
            return {
                "min": raw.get("min"),
                "max": raw.get("max"),
                "recomendada_amigurumi": raw.get("recomendada_amigurumi"),
            }
        if isinstance(raw, (int, float)):
            val = float(raw)
            return {"min": val, "max": val, "recomendada_amigurumi": None}
        if isinstance(raw, str):
            txt = raw.replace(",", ".")
            rec_amig: Optional[float] = None
            m_amig = re.search(r"amigurumi[^0-9]*(\d+(?:\.\d+)?)", txt, flags=re.IGNORECASE)
            if m_amig:
                rec_amig = float(m_amig.group(1))
                txt = txt[: m_amig.start()] + txt[m_amig.end() :]
            nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", txt)]
            if len(nums) >= 2:
                return {"min": nums[0], "max": nums[1], "recomendada_amigurumi": rec_amig}
            if len(nums) == 1:
                return {"min": nums[0], "max": nums[0], "recomendada_amigurumi": rec_amig}
        return {"min": None, "max": None, "recomendada_amigurumi": None}

    @staticmethod
    def _obter_apresentacoes(fio: Dict[str, Any]) -> List[Dict[str, Any]]:
        apresentacoes = fio.get("apresentacoes")
        if apresentacoes:
            return apresentacoes
        if "metragem_m" in fio and "peso_g" in fio:
            return [
                {
                    "nome": f"Padrão ({fio['peso_g']}g / {fio['metragem_m']}m)",
                    "peso_g": fio["peso_g"],
                    "metragem_m": fio["metragem_m"],
                }
            ]
        return []

    def buscar(self, termo: str) -> Dict[str, Any]:
        """Busca exata por ID ou parcial (case-insensitive, ignorando acentos e hífen/underscore)."""
        termo_norm = self._normalizar(termo)
        termo_slug = re.sub(r"[\s\-]+", "_", termo_norm)
        if termo_norm in self._por_id:
            return self._por_id[termo_norm]
        if termo_slug in self._por_id:
            return self._por_id[termo_slug]

        matches = [
            f
            for f in self.fios
            if termo_norm in self._normalizar(f["id"])
            or termo_slug in self._normalizar(f["id"])
            or termo_norm in self._normalizar(f["nome"])
            or termo_norm in self._normalizar(f"{f['marca']} {f['nome']}")
        ]
        if not matches:
            tokens = [t for t in re.split(r"[\s\-_/]+", termo_norm) if t]
            if tokens:
                matches = [
                    f
                    for f in self.fios
                    if all(
                        tok in self._normalizar(f"{f['id']} {f['marca']} {f['nome']}")
                        for tok in tokens
                    )
                ]
        if not matches:
            raise KeyError(f"Nenhum fio encontrado para '{termo}'.")
        # Prioriza correspondência exata de nome se houver múltiplas
        for m in matches:
            if self._normalizar(m["nome"]) == termo_norm:
                return m
        return matches[0]

    def calcular_novelos_por_fio(
        self,
        termo_fio: str,
        metragem_estimada_m: float,
        margem_seguranca: float = 0.20,
    ) -> Dict[str, Any]:
        """Calcula novelos e peso total para todas as apresentações cadastradas do fio."""
        fio = self.buscar(termo_fio)
        opcoes = []
        for ap in self._obter_apresentacoes(fio):
            calc = calcular_novelos(metragem_estimada_m, ap["metragem_m"], margem_seguranca)
            opcoes.append(
                {
                    "apresentacao": ap["nome"],
                    "peso_novelo_g": ap["peso_g"],
                    "metragem_novelo_m": ap["metragem_m"],
                    "novelos_necessarios": calc["novelos_necessarios"],
                    "peso_total_compra_g": round(calc["novelos_necessarios"] * ap["peso_g"], 1),
                    "metragem_total_compra_m": round(calc["novelos_necessarios"] * ap["metragem_m"], 1),
                }
            )

        return {
            "fio_id": fio["id"],
            "fio_nome": f"{fio['marca']} - {fio['nome']}",
            "tex": fio.get("tex"),
            "metragem_base_m": round(metragem_estimada_m, 2),
            "margem_percentual": round(margem_seguranca * 100, 1),
            "metragem_com_margem_m": round(metragem_estimada_m * (1.0 + margem_seguranca), 2),
            "opcoes_compra": opcoes,
        }

    def validar_agulha(
        self,
        termo_fio: str,
        agulha_mm: float,
        amigurumi: bool = False,
    ) -> Dict[str, Any]:
        """Valida se a agulha informada é compatível com a faixa técnica do fio."""
        fio = self.buscar(termo_fio)
        faixa = self._parse_faixa_agulha(fio.get("agulha_croche_mm"))
        min_mm = faixa.get("min")
        max_mm = faixa.get("max")
        rec_amig = faixa.get("recomendada_amigurumi")

        faixa_desc = (
            f"{min_mm} mm" if min_mm == max_mm else f"{min_mm} mm a {max_mm} mm"
        )
        status = "COMPATÍVEL"
        observacao = f"Agulha {agulha_mm} mm dentro da faixa padrão ({faixa_desc})."

        if amigurumi and rec_amig is not None:
            if abs(agulha_mm - rec_amig) <= 0.5:
                status = "COMPATÍVEL (AMIGURUMI)"
                observacao = (
                    f"Agulha {agulha_mm} mm adequada para amigurumi "
                    f"(referência: {rec_amig} mm)."
                )
            elif agulha_mm > rec_amig + 0.5:
                status = "ALERTA"
                observacao = (
                    f"Agulha {agulha_mm} mm pode deixar os pontos abertos em amigurumi "
                    f"(referência: {rec_amig} mm)."
                )
            else:
                status = "ALERTA"
                observacao = (
                    f"Agulha {agulha_mm} mm muito fina para este fio em amigurumi "
                    f"(referência: {rec_amig} mm); pode exigir esforço excessivo."
                )
        elif min_mm is not None and max_mm is not None:
            if agulha_mm < min_mm:
                status = "ALERTA"
                observacao = (
                    f"Agulha {agulha_mm} mm abaixo da faixa padrão ({faixa_desc}). "
                    f"A peça ficará mais rígida e densa."
                )
            elif agulha_mm > max_mm:
                status = "ALERTA"
                observacao = (
                    f"Agulha {agulha_mm} mm acima da faixa padrão ({faixa_desc}). "
                    f"A peça ficará mais frouxa/vazada."
                )

        return {
            "fio_id": fio["id"],
            "fio_nome": f"{fio['marca']} - {fio['nome']}",
            "tex": fio.get("tex"),
            "agulha_informada_mm": agulha_mm,
            "faixa_padrao_mm": faixa,
            "modo_amigurumi": amigurumi,
            "status": status,
            "observacao": observacao,
        }

    def listar_equivalentes(
        self,
        termo_fio: str,
        tolerancia_tex: float = 0.15,
    ) -> Dict[str, Any]:
        """Retorna equivalentes diretos do catálogo + sugestões por proximidade de Tex (±15%)."""
        fio = self.buscar(termo_fio)
        diretos_ids = set(fio.get("equivalentes_ids") or fio.get("equivalentes") or [])
        diretos = [self._por_id[eid] for eid in diretos_ids if eid in self._por_id]

        por_tex = []
        tex_base = fio.get("tex")
        if tex_base:
            for outro in self.fios:
                if outro["id"] == fio["id"] or outro["id"] in diretos_ids:
                    continue
                tex_outro = outro.get("tex")
                if not tex_outro:
                    continue
                diff = abs(tex_outro - tex_base) / tex_base
                if diff <= tolerancia_tex:
                    por_tex.append(
                        {
                            "id": outro["id"],
                            "nome": f"{outro['marca']} - {outro['nome']}",
                            "composicao": outro["composicao"],
                            "tex": tex_outro,
                            "variacao_tex_pct": round(diff * 100, 1),
                        }
                    )
            por_tex.sort(key=lambda x: x["variacao_tex_pct"])

        return {
            "fio_base": {
                "id": fio["id"],
                "nome": f"{fio['marca']} - {fio['nome']}",
                "tex": tex_base,
                "composicao": fio["composicao"],
            },
            "equivalentes_diretos": [
                {
                    "id": d["id"],
                    "nome": f"{d['marca']} - {d['nome']}",
                    "composicao": d["composicao"],
                    "tex": d.get("tex"),
                }
                for d in diretos
            ],
            "similares_por_tex": por_tex,
        }


def _clean_instruction(text: str) -> str:
    cleaned = text.strip()
    for pattern in IGNORED_MODIFIERS:
        cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
    # Normaliza abreviações US compostas de duas palavras
    cleaned = re.sub(r"\bsl\s+st\b", "slst", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\binv\s+dec\b", "inv-dec", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip(" ,.;:")


def _detect_family(stitch: str) -> Optional[str]:
    if stitch in US_STITCHES:
        return "US"
    if stitch in BR_STITCHES:
        return "BR"
    return None


def _parse_atomic_segment(segment: str) -> Tuple[int, int, List[str], set[str]]:
    consumed = 0
    produced = 0
    warnings: List[str] = []
    families: set[str] = set()

    parts = [p.strip() for p in re.split(r"[,;+]", segment) if p.strip()]
    for part in parts:
        m_cluster = re.match(r"^__cluster_(\d+)_(\d+)__$", part)
        if m_cluster:
            consumed += int(m_cluster.group(1))
            produced += int(m_cluster.group(2))
            continue

        m_skip = re.match(
            r"^(pule|pular|pul|sk|skip)\s+(\d+)(?:\s+(?:pts?|pontos?|pb|pa|mpa|corr|sts?|stitch(?:es)?|sc|hdc|dc|tr|ch))?$",
            part,
            flags=re.IGNORECASE,
        )
        if m_skip:
            fam = _detect_family(m_skip.group(1).lower())
            if fam:
                families.add(fam)
            consumed += int(m_skip.group(2))
            continue

        m_std = re.match(r"^(\d+)\s*([a-zA-ZÀ-ÿ][a-zA-ZÀ-ÿ0-9\-]*)$", part, flags=re.IGNORECASE)
        if m_std:
            qty = int(m_std.group(1))
            stitch = m_std.group(2).lower()
            if stitch in STITCH_RULES:
                c, p = STITCH_RULES[stitch]
                consumed += qty * c
                produced += qty * p
                fam = _detect_family(stitch)
                if fam:
                    families.add(fam)
                continue

        m_rev = re.match(r"^([a-zA-ZÀ-ÿ][a-zA-ZÀ-ÿ0-9\-]*)\s+(\d+)$", part, flags=re.IGNORECASE)
        if m_rev:
            stitch = m_rev.group(1).lower()
            qty = int(m_rev.group(2))
            if stitch in STITCH_RULES:
                c, p = STITCH_RULES[stitch]
                consumed += qty * c
                produced += qty * p
                fam = _detect_family(stitch)
                if fam:
                    families.add(fam)
                continue

        m_single = re.match(r"^([a-zA-ZÀ-ÿ][a-zA-ZÀ-ÿ0-9\-]*)$", part, flags=re.IGNORECASE)
        if m_single:
            stitch = m_single.group(1).lower()
            if stitch in STITCH_RULES:
                c, p = STITCH_RULES[stitch]
                consumed += c
                produced += p
                fam = _detect_family(stitch)
                if fam:
                    families.add(fam)
                continue

        if re.search(
            r"pb\s+sobre\s+pb|ponto\s+sobre\s+ponto|(?:sc|hdc|dc)\s+in\s+each\s+st",
            part,
            flags=re.IGNORECASE,
        ):
            warnings.append(
                f"Trecho genérico '{part}' detectado; prefira informar a quantidade explícita (ex.: '24 sc' ou '24 pb')."
            )
            continue

        warnings.append(f"Token não reconhecido ignorado na contagem: '{part}'")

    return consumed, produced, warnings, families


def _evaluate_expression_detailed(expr: str) -> Tuple[int, int, List[str], set[str]]:
    cleaned = _clean_instruction(expr)
    warnings: List[str] = []
    families: set[str] = set()
    normalized = cleaned.replace("[", "(").replace("]", ")")

    located_ch_sp = re.compile(
        r"\(([^()]+)\)\s+(?:in\s+(?:the\s+)?(?:next\s+)?ch-(\d+)\s*sp|no\s+(?:pr[oó]ximo\s+)?esp(?:a[cç]o)?\s+de\s+(\d+)\s*corr)",
        flags=re.IGNORECASE,
    )
    located_single = re.compile(
        r"\(([^()]+)\)\s+(?:in\s+(?:the\s+)?(?:same|next)\s+(?:st|sp|ch-sp)|no\s+(?:mesmo|pr[oó]ximo)\s+(?:ponto|pt|p\.\s*base|esp))",
        flags=re.IGNORECASE,
    )

    inner_after = re.compile(
        r"\(([^()]+)\)\s*(?:x|\*)\s*(\d+)|\(([^()]+)\)\s*(\d+)\s*x",
        flags=re.IGNORECASE,
    )
    inner_before = re.compile(r"(\d+)\s*(?:x|\*)\s*\(([^()]+)\)", flags=re.IGNORECASE)

    def _eval_recursive(text: str) -> Tuple[int, int]:
        c_acc = 0
        p_acc = 0
        while True:
            match_sp = located_ch_sp.search(text)
            if match_sp:
                inner_txt = match_sp.group(1)
                sp_consumed = int(match_sp.group(2) or match_sp.group(3))
                _, ip, iw, ifam = _parse_atomic_segment(inner_txt)
                warnings.extend(iw)
                families.update(ifam)
                text = (
                    text[: match_sp.start()]
                    + f" __cluster_{sp_consumed}_{ip}__ "
                    + text[match_sp.end() :]
                )
                continue

            match_st = located_single.search(text)
            if match_st:
                inner_txt = match_st.group(1)
                _, ip, iw, ifam = _parse_atomic_segment(inner_txt)
                warnings.extend(iw)
                families.update(ifam)
                text = (
                    text[: match_st.start()]
                    + f" __cluster_1_{ip}__ "
                    + text[match_st.end() :]
                )
                continue

            match = inner_after.search(text)
            if match:
                inner_txt = match.group(1) or match.group(3)
                mult = int(match.group(2) or match.group(4))
                ic, ip, iw, ifam = _parse_atomic_segment(inner_txt)
                warnings.extend(iw)
                families.update(ifam)
                c_acc += ic * mult
                p_acc += ip * mult
                text = text[: match.start()] + " " + text[match.end() :]
                continue

            match_b = inner_before.search(text)
            if match_b:
                mult = int(match_b.group(1))
                inner_txt = match_b.group(2)
                ic, ip, iw, ifam = _parse_atomic_segment(inner_txt)
                warnings.extend(iw)
                families.update(ifam)
                c_acc += ic * mult
                p_acc += ip * mult
                text = text[: match_b.start()] + " " + text[match_b.end() :]
                continue

            plain_group = re.search(r"\(([^()]+)\)", text)
            if plain_group:
                ic, ip, iw, ifam = _parse_atomic_segment(plain_group.group(1))
                warnings.extend(iw)
                families.update(ifam)
                c_acc += ic
                p_acc += ip
                text = text[: plain_group.start()] + " " + text[plain_group.end() :]
                continue

            break

        rem = text.strip(" ,.;:")
        if rem:
            rc, rp, rw, rfam = _parse_atomic_segment(rem)
            warnings.extend(rw)
            families.update(rfam)
            c_acc += rc
            p_acc += rp
        return c_acc, p_acc

    total_consumed, total_produced = _eval_recursive(normalized)
    return total_consumed, total_produced, warnings, families


def evaluate_expression(expr: str) -> Tuple[int, int, List[str]]:
    c, p, w, _ = _evaluate_expression_detailed(expr)
    return c, p, w


def parse_row_line(line: str) -> Optional[Tuple[str, List[int], str, Optional[int]]]:
    m = re.match(
        r"^\s*((?:Carr\.?|Carreira|Volta|V\.?|Rnd\.?|Round|Row|R\.?)\s*(\d+)(?:\s*(?:a|até|to|-|–)\s*(\d+))?)\s*:\s*(.+)$",
        line.strip(),
        flags=re.IGNORECASE,
    )
    if not m:
        return None

    label = m.group(1).strip()
    start_n = int(m.group(2))
    end_n = int(m.group(3)) if m.group(3) else start_n
    row_numbers = list(range(start_n, end_n + 1))
    body = m.group(4).strip()

    declared_total: Optional[int] = None
    m_total = re.search(
        r"\((\d+)(?:\s*(?:pontos?|pts?|pb|pa|mpa|corr|sts?|stitch(?:es)?|sc|hdc|dc|tr|dtr|ch))?\)\s*\.?\s*$",
        body,
        flags=re.IGNORECASE,
    )
    if m_total:
        declared_total = int(m_total.group(1))
        body = body[: m_total.start()].strip()

    return label, row_numbers, body, declared_total


def audit_recipe(recipe_text: str) -> RecipeAuditReport:
    results: List[RowAuditResult] = []
    previous_total: Optional[int] = None
    saw_heading = False
    recipe_families: set[str] = set()

    for line in recipe_text.splitlines():
        if line.strip().startswith("#"):
            saw_heading = True
            continue

        parsed = parse_row_line(line)
        if not parsed:
            continue

        label, row_numbers, body, declared_total = parsed
        if saw_heading and row_numbers[0] == 1:
            previous_total = None
        saw_heading = False

        is_magic_ring = bool(
            re.search(r"anel\s+m[aá]gico|\bam\b|magic\s+ring|\bmr\b", body, flags=re.IGNORECASE)
        )
        body_no_am = re.sub(
            r"(?:no|em|in|into)?\s*(?:a\s+|the\s+)?(?:anel\s+m[aá]gico|\bam\b|magic\s+ring|\bmr\b)",
            "",
            body,
            flags=re.IGNORECASE,
        ).strip()

        consumed, produced, warnings, row_families = _evaluate_expression_detailed(body_no_am)
        is_foundation_chain = (
            previous_total is None and not is_magic_ring and consumed == 0 and produced > 0
        )
        if is_magic_ring:
            consumed = 0

        errors: List[str] = []
        if row_families:
            recipe_families.update(row_families)
            if len(recipe_families) > 1:
                errors.append(
                    "Mistura de notações detectada (US e PT-BR na mesma receita). "
                    "Use exclusivamente Padrão US (CYC) ou exclusivamente Padrão Brasileiro (PT-BR)."
                )

        if declared_total is not None and produced != declared_total:
            errors.append(
                f"Contagem divergente: a instrução produz {produced} pontos, "
                f"mas o total declarado é {declared_total}."
            )
        elif declared_total is None:
            warnings.append("Total de pontos não declarado ao final da carreira.")

        expected_base = previous_total
        if previous_total is not None and not is_magic_ring and consumed != previous_total:
            errors.append(
                f"Incompatibilidade com a carreira anterior: a instrução consome "
                f"{consumed} pontos de base, mas a carreira anterior terminou com {previous_total}."
            )

        if len(row_numbers) > 1 and consumed != produced:
            errors.append(
                f"Intervalo '{label}' altera a contagem de pontos ({consumed} -> {produced}). "
                f"Carreiras agrupadas devem manter a quantidade constante."
            )

        results.append(
            RowAuditResult(
                label=label,
                row_numbers=row_numbers,
                raw_instruction=body,
                declared_total=declared_total,
                consumed_base=consumed,
                produced_stitches=produced,
                expected_base=expected_base,
                is_magic_ring=is_magic_ring,
                is_foundation_chain=is_foundation_chain,
                errors=errors,
                warnings=warnings,
            )
        )
        previous_total = produced

    all_valid = len(results) > 0 and all(r.ok for r in results)
    if all_valid:
        level = "NÍVEL 1 - MATEMATICAMENTE CONFERIDA"
        summary = f"Auditoria aprovada: {len(results)} bloco(s) de carreiras sem inconsistências."
    else:
        total_err = sum(len(r.errors) for r in results)
        level = "REPROVADA NA AUDITORIA MATEMÁTICA"
        summary = f"Auditoria reprovada: {total_err} erro(s) encontrado(s) em {len(results)} bloco(s)."

    return RecipeAuditReport(
        rows=results, valid=all_valid, validation_level=level, summary=summary
    )


def calcular_novelos(
    metragem_estimada_m: float,
    metragem_por_novelo_m: float,
    margem_seguranca: float = 0.20,
) -> Dict[str, float]:
    if metragem_estimada_m <= 0 or metragem_por_novelo_m <= 0:
        raise ValueError("Metragem estimada e metragem por novelo devem ser maiores que zero.")
    metragem_com_margem = metragem_estimada_m * (1.0 + margem_seguranca)
    novelos = math.ceil(metragem_com_margem / metragem_por_novelo_m)
    return {
        "metragem_base_m": round(metragem_estimada_m, 2),
        "margem_percentual": round(margem_seguranca * 100, 1),
        "metragem_com_margem_m": round(metragem_com_margem, 2),
        "novelos_necessarios": novelos,
    }


def format_report_text(report: RecipeAuditReport) -> str:
    lines = [
        "=" * 68,
        f"STATUS: {report.validation_level}",
        f"RESUMO: {report.summary}",
        "=" * 68,
    ]
    for r in report.rows:
        status = "OK" if r.ok else "ERRO"
        lines.append(
            f"[{status}] {r.label} | Base esperada: {r.expected_base} | "
            f"Consome: {r.consumed_base} | Produz: {r.produced_stitches} | "
            f"Declarado: {r.declared_total}"
        )
        for err in r.errors:
            lines.append(f"   -> ERRO: {err}")
        for warn in r.warnings:
            lines.append(f"   -> AVISO: {warn}")
    return "\n".join(lines)


def _run_self_tests(catalogo_path: Path) -> None:
    receita_us = """
    ### Corpo (em espiral)
    Rnd 1: 6 sc in MR (6 sts)
    Rnd 2: 6 inc (12 sts)
    Rnd 3: (1 sc, 1 inc) x 6 (18 sts)
    Rnd 4: 1 sc, 1 inc, (2 sc, 1 inc) x 5, 1 sc (24 sts)
    Rnd 5-7: 24 sc (24 sts)
    Rnd 8: (2 sc, 1 inv dec) x 6 (18 sts)
    Rnd 9: (1 sc, 1 sc2tog) x 6 (12 sts)
    Rnd 10: 6 dec (6 sts)

    ### Alça (ida e volta)
    Row 1: ch 10 (10 sts)
    Row 2: 10 sc, ch 1, turn (10 sts)
    """
    rep_us = audit_recipe(receita_us)
    assert rep_us.valid, f"Falha na receita US válida!\n{format_report_text(rep_us)}"
    print("--- TESTE 1A: AUDITORIA DE RECEITA (PADRÃO US) ---")
    print(format_report_text(rep_us))

    receita_br = """
    Carr. 1: 6 pb no anel mágico (6 pontos)
    Carr. 2: 6 aum (12 pontos)
    Carr. 3: (1 pb, 1 aum) x 6 (18 pontos)
    Carr. 4: 1 pb, 1 aum, (2 pb, 1 aum) x 5, 1 pb (24 pontos)
    Carr. 5 a 7: 24 pb (24 pontos)
    Carr. 8: (2 pb, 1 dim) x 6 (18 pontos)
    Carr. 9: (1 pb, 1 dim) x 6 (12 pontos)
    Carr. 10: 6 dim (6 pontos)
    """
    rep_br = audit_recipe(receita_br)
    assert rep_br.valid, f"Falha na receita PT-BR válida!\n{format_report_text(rep_br)}"
    print("\n--- TESTE 1B: AUDITORIA DE RECEITA (PADRÃO PT-BR) ---")
    print(format_report_text(rep_br))

    receita_mista = """
    Rnd 1: 6 sc in MR (6 sts)
    Rnd 2: 6 aum (12 sts)
    """
    rep_mista = audit_recipe(receita_mista)
    assert not rep_mista.valid, "Receita com mistura US + PT-BR deveria ser reprovada!"

    if catalogo_path.exists():
        cat = CatalogoFios(catalogo_path)
        print("\n--- TESTE 2: CÁLCULO DE NOVELOS VIA CATÁLOGO (Barroco 6, 400m) ---")
        nov = cat.calcular_novelos_por_fio("circulo_barroco_6", 400, 0.20)
        assert nov["opcoes_compra"][0]["novelos_necessarios"] == 3
        print(json.dumps(nov, indent=2, ensure_ascii=False))

        print("\n--- TESTE 3: VALIDAÇÃO DE AGULHA (Amigurumi + 2.5mm) ---")
        ag = cat.validar_agulha("circulo_amigurumi", 2.5, amigurumi=True)
        assert ag["status"].startswith("COMPATÍVEL")
        print(json.dumps(ag, indent=2, ensure_ascii=False))

        print("\n--- TESTE 4: EQUIVALENTES (Anne) ---")
        eq = cat.listar_equivalentes("Anne")
        assert len(eq["equivalentes_diretos"]) >= 2
        print(json.dumps(eq, indent=2, ensure_ascii=False))
    else:
        print(f"\n[AVISO] Catálogo não encontrado em {catalogo_path}; testes de catálogo pulados.")


def build_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Auditor matemático (Nível 1) e consultor técnico de fios de crochê."
    )
    parser.add_argument(
        "--catalogo",
        type=Path,
        default=Path("catalogo_fios_br.json"),
        help="Caminho para o arquivo catalogo_fios_br.json",
    )
    sub = parser.add_subparsers(dest="comando")

    p_aud = sub.add_parser("auditar", help="Audita um arquivo de receita (.txt/.md)")
    p_aud.add_argument("arquivo", type=Path)
    p_aud.add_argument("--json", action="store_true", help="Exibe saída em JSON")

    p_nov = sub.add_parser("novelos", help="Calcula novelos usando o catálogo de fios")
    p_nov.add_argument("--fio", required=True, help="ID ou nome do fio (ex.: 'Anne', 'circulo_amigurumi')")
    p_nov.add_argument("--metros", type=float, required=True, help="Metragem base estimada")
    p_nov.add_argument("--margem", type=float, default=0.20, help="Margem de segurança (padrão: 0.20)")

    p_ag = sub.add_parser("agulha", help="Valida compatibilidade entre fio e agulha")
    p_ag.add_argument("--fio", required=True, help="ID ou nome do fio")
    p_ag.add_argument("--mm", type=float, required=True, help="Tamanho da agulha em mm")
    p_ag.add_argument("--amigurumi", action="store_true", help="Aplica regra de tensão para amigurumi")

    p_eq = sub.add_parser("equivalentes", help="Lista fios equivalentes diretos e por Tex")
    p_eq.add_argument("--fio", required=True, help="ID ou nome do fio")
    p_eq.add_argument("--tolerancia", type=float, default=0.15, help="Tolerância de Tex (padrão: 0.15)")

    sub.add_parser("testar", help="Executa testes automatizados")
    return parser


def main() -> None:
    parser = build_cli()
    args = parser.parse_args()

    if args.comando == "auditar":
        text = args.arquivo.read_text(encoding="utf-8")
        report = audit_recipe(text)
        if args.json:
            print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(format_report_text(report))
        sys.exit(0 if report.valid else 1)

    elif args.comando == "novelos":
        cat = CatalogoFios(args.catalogo)
        res = cat.calcular_novelos_por_fio(args.fio, args.metros, args.margem)
        print(json.dumps(res, indent=2, ensure_ascii=False))

    elif args.comando == "agulha":
        cat = CatalogoFios(args.catalogo)
        res = cat.validar_agulha(args.fio, args.mm, amigurumi=args.amigurumi)
        print(json.dumps(res, indent=2, ensure_ascii=False))

    elif args.comando == "equivalentes":
        cat = CatalogoFios(args.catalogo)
        res = cat.listar_equivalentes(args.fio, tolerancia_tex=args.tolerancia)
        print(json.dumps(res, indent=2, ensure_ascii=False))

    else:
        _run_self_tests(args.catalogo)


if __name__ == "__main__":
    main()
