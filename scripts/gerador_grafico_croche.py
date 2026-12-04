#!/usr/bin/env python3
"""
gerador_grafico_croche.py (v1.0)
--------------------------------
Gerador determinístico de gráficos vetoriais (SVG / PNG) de crochê com símbolos
internacionais padrão CYC a partir de receitas auditadas (.md/.txt) em Padrão US ou PT-BR.

Funcionalidades:
- Lê diretamente arquivos de receita no formato do `auditor_receita_croche.py`.
- Suporta layouts: `auto`, `circular`, `quadrado` (granny squares / motivos) e `linear` (ida e volta).
- Desenha símbolos vetoriais CYC exatos: MR, ch (○), sl st (•), sc (×), hdc (T), dc (Ŧ), tr (⫧),
  dtr, aumentos/leques convergentes na base e diminuições convergentes no topo.
- Gera legenda automática (US + PT-BR), contagem de pontos por volta e paleta de cores por parte.
- Exportação opcional para PNG via `rsvg-convert` ou `inkscape` (`--png`).
"""

from __future__ import annotations

import argparse
import html
import math
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Mapeamento canônico de siglas US e PT-BR -> (tipo_base, consome, produz, lista_simbolos)
# Cada símbolo produzido é uma string em: {"sc", "hdc", "dc", "tr", "dtr", "slst", "ch"}
CANONICAL_STITCH: Dict[str, Tuple[int, List[str]]] = {
    # Básicos (consome 1, produz 1)
    "sc": (1, ["sc"]),
    "pb": (1, ["sc"]),
    "hdc": (1, ["hdc"]),
    "mpa": (1, ["hdc"]),
    "dc": (1, ["dc"]),
    "pa": (1, ["dc"]),
    "tr": (1, ["tr"]),
    "pad": (1, ["tr"]),
    "dtr": (1, ["dtr"]),
    "pat": (1, ["dtr"]),
    "slst": (1, ["slst"]),
    "pbx": (1, ["slst"]),
    "st": (1, ["sc"]),
    "sts": (1, ["sc"]),
    "pt": (1, ["sc"]),
    "pts": (1, ["sc"]),
    "ponto": (1, ["sc"]),
    "pontos": (1, ["sc"]),
    # Aumentos (consome 1, produz 2 ou 3)
    "inc": (1, ["sc", "sc"]),
    "aum": (1, ["sc", "sc"]),
    "inc-sc": (1, ["sc", "sc"]),
    "aum-pb": (1, ["sc", "sc"]),
    "inc-hdc": (1, ["hdc", "hdc"]),
    "aum-mpa": (1, ["hdc", "hdc"]),
    "inc-dc": (1, ["dc", "dc"]),
    "aum-pa": (1, ["dc", "dc"]),
    "inc3": (1, ["sc", "sc", "sc"]),
    "inc-3": (1, ["sc", "sc", "sc"]),
    "aumt": (1, ["sc", "sc", "sc"]),
    "aum-triplo": (1, ["sc", "sc", "sc"]),
    # Diminuições (consome 2 ou 3, produz 1)
    "dec": (2, ["dec-sc"]),
    "inv-dec": (2, ["dec-sc"]),
    "sc2tog": (2, ["dec-sc"]),
    "dim": (2, ["dec-sc"]),
    "dim-pb": (2, ["dec-sc"]),
    "hdc2tog": (2, ["dec-hdc"]),
    "dim-mpa": (2, ["dec-hdc"]),
    "dc2tog": (2, ["dec-dc"]),
    "dim-pa": (2, ["dec-dc"]),
    "tr2tog": (2, ["dec-tr"]),
    "dec3": (3, ["dec3-sc"]),
    "sc3tog": (3, ["dec3-sc"]),
    "dimt": (3, ["dec3-sc"]),
    "dim-tripla": (3, ["dec3-sc"]),
    "hdc3tog": (3, ["dec3-hdc"]),
    "dc3tog": (3, ["dec3-dc"]),
    # Correntinhas (consome 0, produz 1)
    "ch": (0, ["ch"]),
    "chs": (0, ["ch"]),
    "chain": (0, ["ch"]),
    "chains": (0, ["ch"]),
    "corr": (0, ["ch"]),
    "correntinha": (0, ["ch"]),
    "correntinhas": (0, ["ch"]),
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

DEFAULT_PALETTE = [
    "#C25E60",  # Cor A — Rosa Antigo / Terracota
    "#A8844A",  # Cor B — Areia / Dourado Suave (legível no lugar de creme claro)
    "#4B7B65",  # Cor C — Verde Sálvia
    "#4A6FA5",  # Cor D — Azul Petróleo
    "#7E5A9B",  # Cor E — Ameixa Suave
    "#B86B35",  # Cor F — Caramelo
]

STITCH_HEIGHT_PX: Dict[str, float] = {
    "slst": 10.0,
    "ch": 12.0,
    "sc": 22.0,
    "dec-sc": 22.0,
    "dec3-sc": 22.0,
    "hdc": 30.0,
    "dec-hdc": 30.0,
    "dec3-hdc": 30.0,
    "dc": 42.0,
    "dec-dc": 42.0,
    "dec3-dc": 42.0,
    "tr": 54.0,
    "dec-tr": 54.0,
    "dtr": 64.0,
}

LEGEND_INFO: Dict[str, Tuple[str, str]] = {
    "mr": ("MR / AM", "Anel Mágico"),
    "ch": ("ch / corr", "Correntinha"),
    "slst": ("sl st / pbx", "Ponto Baixíssimo"),
    "sc": ("sc / pb", "Ponto Baixo"),
    "hdc": ("hdc / mpa", "Meio Ponto Alto"),
    "dc": ("dc / pa", "Ponto Alto"),
    "tr": ("tr / pad", "Ponto Alto Duplo"),
    "dtr": ("dtr / pat", "Ponto Alto Triplo"),
    "dec-sc": ("dec / dim", "Diminuição (2 pts juntos)"),
    "dec-hdc": ("hdc2tog / dim-mpa", "Diminuição em mpa"),
    "dec-dc": ("dc2tog / dim-pa", "Diminuição em pa"),
    "dec-tr": ("tr2tog / dim-pad", "Diminuição em pad"),
    "dec3-sc": ("sc3tog / dimT", "Diminuição Tripla"),
}


@dataclass
class StitchOp:
    """Uma operação atômica (pode ser 1 ponto, aumento, leque no mesmo ponto/espaço ou skip)."""

    consumed: int
    symbols: List[str]  # vazio para skip
    is_cluster: bool = False  # True para aumentos/leques/cantos no mesmo ponto/espaço
    is_corner_candidate: bool = False  # True se contém ch ou 3+ pontos em um canto


@dataclass
class ParsedRound:
    label: str
    number: int
    is_row: bool  # True para Row (linear), False para Rnd/Carr.
    is_magic_ring: bool
    ops: List[StitchOp]
    color_group: int
    color_label: str
    declared_total: Optional[int] = None
    part_heading: str = ""

    @property
    def total_produced(self) -> int:
        return sum(len(op.symbols) for op in self.ops)

    @property
    def total_consumed(self) -> int:
        return 0 if self.is_magic_ring else sum(op.consumed for op in self.ops)


@dataclass
class PlacedStitch:
    symbol: str
    top: Tuple[float, float]
    bases: List[Tuple[float, float]]
    color: str
    round_num: int
    tangent_angle: float = 0.0  # usado para orientar elipses de `ch`
    is_cluster_member: bool = False


def _clean_instruction(text: str) -> str:
    cleaned = text.strip()
    for pattern in IGNORED_MODIFIERS:
        cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bsl\s+st\b", "slst", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\binv\s+dec\b", "inv-dec", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip(" ,.;:")


def _parse_atomic_ops(segment: str) -> List[StitchOp]:
    ops: List[StitchOp] = []
    parts = [p.strip() for p in re.split(r"[,;+]", segment) if p.strip()]
    for part in parts:
        m_skip = re.match(
            r"^(?:pule|pular|pul|sk|skip)\s+(\d+)(?:\s+(?:pts?|pontos?|pb|pa|mpa|corr|sts?|stitch(?:es)?|sc|hdc|dc|tr|ch))?$",
            part,
            flags=re.IGNORECASE,
        )
        if m_skip:
            for _ in range(int(m_skip.group(1))):
                ops.append(StitchOp(consumed=1, symbols=[]))
            continue

        m_std = re.match(r"^(\d+)\s*([a-zA-ZÀ-ÿ][a-zA-ZÀ-ÿ0-9\-]*)$", part, flags=re.IGNORECASE)
        if m_std:
            qty = int(m_std.group(1))
            stitch = m_std.group(2).lower()
            if stitch in CANONICAL_STITCH:
                c, syms = CANONICAL_STITCH[stitch]
                is_cl = len(syms) > 1
                is_corn = len(syms) >= 3
                for _ in range(qty):
                    ops.append(
                        StitchOp(
                            consumed=c,
                            symbols=list(syms),
                            is_cluster=is_cl,
                            is_corner_candidate=is_corn,
                        )
                    )
                continue

        m_rev = re.match(r"^([a-zA-ZÀ-ÿ][a-zA-ZÀ-ÿ0-9\-]*)\s+(\d+)$", part, flags=re.IGNORECASE)
        if m_rev:
            stitch = m_rev.group(1).lower()
            qty = int(m_rev.group(2))
            if stitch in CANONICAL_STITCH:
                c, syms = CANONICAL_STITCH[stitch]
                is_cl = len(syms) > 1
                is_corn = len(syms) >= 3
                for _ in range(qty):
                    ops.append(
                        StitchOp(
                            consumed=c,
                            symbols=list(syms),
                            is_cluster=is_cl,
                            is_corner_candidate=is_corn,
                        )
                    )
                continue

        m_single = re.match(r"^([a-zA-ZÀ-ÿ][a-zA-ZÀ-ÿ0-9\-]*)$", part, flags=re.IGNORECASE)
        if m_single:
            stitch = m_single.group(1).lower()
            if stitch in CANONICAL_STITCH:
                c, syms = CANONICAL_STITCH[stitch]
                ops.append(
                    StitchOp(
                        consumed=c,
                        symbols=list(syms),
                        is_cluster=len(syms) > 1,
                        is_corner_candidate=len(syms) >= 3,
                    )
                )
                continue

    return ops


def _parse_expression_ops(expr: str) -> List[StitchOp]:
    """Expande parênteses, colchetes, multiplicadores e agrupamentos in same st / in ch-N sp em ordem exata."""
    cleaned = _clean_instruction(expr)
    text = cleaned.replace("[", "(").replace("]", ")")

    # Substitui agrupamentos localizados por tokens indexados preservando ordem exata
    cluster_store: Dict[str, StitchOp] = {}
    counter = 0

    located_ch_sp = re.compile(
        r"\(([^()]+)\)\s+(?:in\s+(?:the\s+)?(?:next\s+)?ch-(\d+)\s*sp|no\s+(?:pr[oó]ximo\s+)?esp(?:a[cç]o)?\s+de\s+(\d+)\s*corr)",
        flags=re.IGNORECASE,
    )
    located_single = re.compile(
        r"\(([^()]+)\)\s+(?:in\s+(?:the\s+)?(?:same|next)\s+(?:st|sp|ch-sp)|no\s+(?:mesmo|pr[oó]ximo)\s+(?:ponto|pt|p\.\s*base|esp))",
        flags=re.IGNORECASE,
    )

    def _make_cluster(inner_txt: str, consumed_n: int, from_ch_sp: bool) -> str:
        nonlocal counter
        inner_ops = _parse_atomic_ops(inner_txt)
        syms: List[str] = []
        for op in inner_ops:
            syms.extend(op.symbols)
        has_ch = "ch" in syms
        is_corn = has_ch or from_ch_sp or (len(syms) == 3 and all(s == "sc" for s in syms))
        tok = f"__CL{counter}__"
        counter += 1
        cluster_store[tok] = StitchOp(
            consumed=consumed_n,
            symbols=syms,
            is_cluster=True,
            is_corner_candidate=is_corn,
        )
        return f" {tok} "

    while True:
        m_sp = located_ch_sp.search(text)
        if m_sp:
            ch_n = int(m_sp.group(2) or m_sp.group(3))
            tok = _make_cluster(m_sp.group(1), ch_n, from_ch_sp=True)
            text = text[: m_sp.start()] + tok + text[m_sp.end() :]
            continue
        m_st = located_single.search(text)
        if m_st:
            tok = _make_cluster(m_st.group(1), 1, from_ch_sp=False)
            text = text[: m_st.start()] + tok + text[m_st.end() :]
            continue
        break

    # Expande grupos com multiplicador preservando a ordem exata da esquerda para a direita
    inner_after = re.compile(
        r"\(([^()]+)\)\s*(?:x|\*)\s*(\d+)|\(([^()]+)\)\s*(\d+)\s*x",
        flags=re.IGNORECASE,
    )
    inner_before = re.compile(r"(\d+)\s*(?:x|\*)\s*\(([^()]+)\)", flags=re.IGNORECASE)

    while True:
        m = inner_after.search(text)
        if m:
            inner_txt = (m.group(1) or m.group(3)).strip()
            mult = int(m.group(2) or m.group(4))
            expanded = ", ".join([inner_txt] * mult)
            text = text[: m.start()] + expanded + text[m.end() :]
            continue
        mb = inner_before.search(text)
        if mb:
            mult = int(mb.group(1))
            inner_txt = mb.group(2).strip()
            expanded = ", ".join([inner_txt] * mult)
            text = text[: mb.start()] + expanded + text[mb.end() :]
            continue
        mp = re.search(r"\(([^()]+)\)", text)
        if mp:
            text = text[: mp.start()] + mp.group(1) + text[mp.end() :]
            continue
        break

    # Converte os tokens lineares finais em StitchOp preservando ordem
    ops: List[StitchOp] = []
    parts = [p.strip() for p in re.split(r"[,;+]", text) if p.strip()]
    for part in parts:
        if part in cluster_store:
            cl = cluster_store[part]
            ops.append(
                StitchOp(
                    consumed=cl.consumed,
                    symbols=list(cl.symbols),
                    is_cluster=cl.is_cluster,
                    is_corner_candidate=cl.is_corner_candidate,
                )
            )
        else:
            ops.extend(_parse_atomic_ops(part))
    return ops


def parse_recipe_file(text: str) -> Tuple[str, List[ParsedRound]]:
    """Extrai título e lista de voltas/carreiras estruturadas de um arquivo .md/.txt."""
    title = "Gráfico de Crochê"
    rounds: List[ParsedRound] = []
    color_group = -1
    current_color_label = "Cor Principal"
    current_part_heading = ""
    row_pattern = re.compile(
        r"^\s*((?:Carr\.?|Carreira|Volta|V\.?|Rnd\.?|Round|Row|R\.?)\s*(\d+)(?:\s*(?:a|até|to|-|–)\s*(\d+))?)\s*:\s*(.+)$",
        flags=re.IGNORECASE,
    )

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("# ") and title == "Gráfico de Crochê":
            title = line[2:].strip()
            continue

        # Detecta mudança de parte / cor em subtítulos ### ou ####
        if line.startswith("###") or line.startswith("####"):
            heading_clean = line.lstrip("#").strip()
            current_part_heading = heading_clean
            m_cor = re.search(r"(Cor\s+[A-Z][^)—–]*)", heading_clean, flags=re.IGNORECASE)
            if m_cor:
                color_group += 1
                current_color_label = m_cor.group(1).strip(" ()—–-")
            elif re.search(r"parte\s+\d+", heading_clean, flags=re.IGNORECASE):
                color_group += 1
                current_color_label = heading_clean
            continue

        m = row_pattern.match(line)
        if not m:
            continue

        prefix_full = m.group(1).strip()
        start_n = int(m.group(2))
        end_n = int(m.group(3)) if m.group(3) else start_n
        body = m.group(4).strip()
        is_row = bool(re.match(r"^row\b", prefix_full, flags=re.IGNORECASE))

        declared_total: Optional[int] = None
        m_total = re.search(
            r"\((\d+)(?:\s*(?:pontos?|pts?|pb|pa|mpa|corr|sts?|stitch(?:es)?|sc|hdc|dc|tr|dtr|ch))?\)\s*\.?\s*$",
            body,
            flags=re.IGNORECASE,
        )
        if m_total:
            declared_total = int(m_total.group(1))
            body = body[: m_total.start()].strip()

        is_magic_ring = bool(
            re.search(r"anel\s+m[aá]gico|\bam\b|magic\s+ring|\bmr\b", body, flags=re.IGNORECASE)
        )
        body_no_mr = re.sub(
            r"(?:no|em|in|into)?\s*(?:a\s+|the\s+)?(?:anel\s+m[aá]gico|\bam\b|magic\s+ring|\bmr\b)",
            "",
            body,
            flags=re.IGNORECASE,
        ).strip()

        ops = _parse_expression_ops(body_no_mr)
        if color_group < 0:
            color_group = 0

        prefix_word = prefix_full.split()[0]
        for n in range(start_n, end_n + 1):
            rounds.append(
                ParsedRound(
                    label=f"{prefix_word} {n}" if start_n != end_n else prefix_full,
                    number=n,
                    is_row=is_row,
                    is_magic_ring=is_magic_ring and n == start_n,
                    ops=ops,
                    color_group=color_group,
                    color_label=current_color_label,
                    declared_total=declared_total,
                    part_heading=current_part_heading,
                )
            )

    return title, rounds


def _detect_four_corners(rnd: ParsedRound) -> Optional[List[int]]:
    """Retorna os 4 índices de ops que representam os 4 cantos de uma volta quadrada, se houver."""
    # Prioridade 1: exatamente 4 clusters que contêm `ch` (ex.: (2 dc, 2 ch, 2 dc))
    ch_corners = [i for i, op in enumerate(rnd.ops) if op.is_cluster and "ch" in op.symbols]
    if len(ch_corners) == 4:
        return ch_corners
    # Prioridade 2: exatamente 4 clusters candidatos a canto (ex.: (3 sc) in ch-2 sp ou inc3)
    cand_corners = [i for i, op in enumerate(rnd.ops) if op.is_corner_candidate]
    if len(cand_corners) == 4:
        return cand_corners
    return None


def _dominant_height(rnd: ParsedRound) -> float:
    heights = [STITCH_HEIGHT_PX.get(s, 28.0) for op in rnd.ops for s in op.symbols if s != "ch"]
    if not heights:
        return 24.0
    heights.sort()
    return heights[len(heights) // 2]


def _layout_radial_and_square(
    rounds: List[ParsedRound],
    layout_mode: str,
    palette: List[str],
) -> Tuple[List[PlacedStitch], List[Tuple[int, Tuple[float, float], str]], float, float]:
    """
    Calcula posições exatas (base e topo) de cada ponto em layouts circular ou quadrado.
    Retorna: (placed_stitches, round_badges, center_xy_radius_bound, half_canvas)
    """
    placed: List[PlacedStitch] = []
    badges: List[Tuple[int, Tuple[float, float], str]] = []
    prev_tops: List[Tuple[float, float]] = []

    current_radius = 18.0
    current_square_half = 0.0
    has_entered_square = False

    for rnd in rounds:
        color = palette[rnd.color_group % len(palette)]
        corners = _detect_four_corners(rnd) if layout_mode == "quadrado" else None
        is_square_round = corners is not None

        if is_square_round:
            has_entered_square = True

        # Calcula os índices de base consumidos para cada op desta volta
        op_bases: List[List[Tuple[float, float]]] = []
        cursor = 0
        for op in rnd.ops:
            if rnd.is_magic_ring or not prev_tops:
                op_bases.append([])
            else:
                pts = []
                for _ in range(op.consumed):
                    pts.append(prev_tops[cursor % len(prev_tops)])
                    cursor += 1
                op_bases.append(pts)

        new_tops: List[Tuple[float, float]] = []

        if not is_square_round and not has_entered_square:
            # --- VOLTA RADIAL (Círculo ou Coração) ---
            dom_h = _dominant_height(rnd)
            base_r = current_radius
            total_prod = max(1, rnd.total_produced)

            # Verifica se há grande variação de alturas (ex.: coração com slst + dc + tr)
            all_syms = [s for op in rnd.ops for s in op.symbols]
            unique_h = {STITCH_HEIGHT_PX.get(s, 28.0) for s in all_syms}
            has_mixed_heights = len(unique_h) >= 3

            # Em volta radial, se houver leques assimétricos (ex.: coração), posiciona os topos
            # uniformemente ao redor do círculo (sentido anti-horário começando em -90° = 12h)
            step_deg = 360.0 / total_prod
            prod_idx = 0
            max_r_this_round = base_r + dom_h

            for op, bases in zip(rnd.ops, op_bases):
                if not op.symbols:
                    continue
                for sym in op.symbols:
                    ang_deg = -90.0 - prod_idx * step_deg
                    ang_rad = math.radians(ang_deg)

                    if has_mixed_heights:
                        h_i = STITCH_HEIGHT_PX.get(sym, dom_h)
                        # Realça suavemente vale (slst) e picos (tr) para evidenciar silhueta
                        r_top = base_r + h_i
                    else:
                        r_top = base_r + dom_h

                    max_r_this_round = max(max_r_this_round, r_top)
                    tx = r_top * math.cos(ang_rad)
                    ty = r_top * math.sin(ang_rad)

                    if rnd.is_magic_ring:
                        bx = base_r * math.cos(ang_rad)
                        by = base_r * math.sin(ang_rad)
                        stitch_bases = [(bx, by)]
                    elif bases:
                        stitch_bases = bases
                    else:
                        bx = base_r * math.cos(ang_rad)
                        by = base_r * math.sin(ang_rad)
                        stitch_bases = [(bx, by)]

                    placed.append(
                        PlacedStitch(
                            symbol=sym,
                            top=(tx, ty),
                            bases=stitch_bases,
                            color=color,
                            round_num=rnd.number,
                            tangent_angle=ang_deg - 90.0,
                            is_cluster_member=op.is_cluster,
                        )
                    )
                    new_tops.append((tx, ty))
                    prod_idx += 1

            # Badge da volta próximo a 12h
            if new_tops:
                b_ang = math.radians(-82.0)
                b_r = base_r + dom_h * 0.48
                badges.append((rnd.number, (b_r * math.cos(b_ang), b_r * math.sin(b_ang)), color))

            current_radius = max_r_this_round + 5.0
            current_square_half = current_radius

        else:
            # --- VOLTA QUADRADA (Granny Square / Enquadramento / Borda) ---
            dom_h = _dominant_height(rnd)
            if current_square_half == 0.0:
                current_square_half = current_radius
            # Margem ajustada na transição radial -> quadrado para abraçar o motivo central sem folga excessiva
            pad = max(dom_h + 4.0, 26.0)
            if not prev_tops or (len(prev_tops) <= 36 and rnd.number <= 3):
                pad = max(dom_h + 6.0, 34.0)
            S = current_square_half + pad
            current_square_half = S

            assert corners is not None
            c0, c1, c2, c3 = corners

            # Mapeia cada canto em 4 quadrantes (sentido anti-horário):
            # Corner 0 = Top-Left (-S, -S)
            # Corner 1 = Bottom-Left (-S, +S)
            # Corner 2 = Bottom-Right (+S, +S)
            # Corner 3 = Top-Right (+S, -S)
            # Lado 0 (Topo): vai de TR (+S, -S) até TL (-S, -S) passando pelos ops após c3 e antes de c0!
            # Lado 1 (Esquerda): vai de TL (-S, -S) até BL (-S, +S) (ops entre c0 e c1)
            # Lado 2 (Base): vai de BL (-S, +S) até BR (+S, +S) (ops entre c1 e c2)
            # Lado 3 (Direita): vai de BR (+S, +S) até TR (+S, -S) (ops entre c2 e c3)

            corner_coords = [(-S, -S), (-S, S), (S, S), (S, -S)]
            # Vetores de entrada/saída de cada canto (direção do lado que chega e do lado que sai)
            # TL: chega da direita (+1,0), sai pra baixo (0,+1)
            # BL: chega de cima (0,-1), sai pra direita (+1,0)
            # BR: chega da esquerda (-1,0), sai pra cima (0,-1)
            # TR: chega de baixo (0,+1), sai pra esquerda (-1,0)
            corner_in_dir = [(1.0, 0.0), (0.0, -1.0), (-1.0, 0.0), (0.0, 1.0)]
            corner_out_dir = [(0.0, 1.0), (1.0, 0.0), (0.0, -1.0), (-1.0, 0.0)]

            # Separa os símbolos de cada canto: metade antes do vértice (lado anterior),
            # miolo no vértice (ch-2 ou ponto central de inc3), metade depois do vértice (próximo lado).
            def _split_corner(syms: List[str]) -> Tuple[List[str], List[str], List[str]]:
                if "ch" in syms:
                    first_ch = syms.index("ch")
                    last_ch = len(syms) - 1 - syms[::-1].index("ch")
                    return syms[:first_ch], syms[first_ch : last_ch + 1], syms[last_ch + 1 :]
                if len(syms) == 3:
                    return [syms[0]], [syms[1]], [syms[2]]
                mid = len(syms) // 2
                return syms[:mid], [], syms[mid:]

            # Conta pontos em cada um dos 4 lados (incluindo os braços dos cantos que pertencem ao lado)
            corner_splits = [_split_corner(rnd.ops[ci].symbols) for ci in corners]

            # Sequência de itens (op_idx, sym_idx_in_op, sym) pertencentes a cada lado:
            # Cada lado s (0=Topo, 1=Esq, 2=Base, 3=Dir) vai do canto prev_c até o canto next_c:
            # - Lado 0 (Topo): canto 3 (saída) -> ops (c3+1 .. end-1) -> ops (0 .. c0-1) -> canto 0 (entrada)
            # - Lado 1 (Esq):  canto 0 (saída) -> ops (c0+1 .. c1-1) -> canto 1 (entrada)
            # - Lado 2 (Base): canto 1 (saída) -> ops (c1+1 .. c2-1) -> canto 2 (entrada)
            # - Lado 3 (Dir):  canto 2 (saída) -> ops (c2+1 .. c3-1) -> canto 3 (entrada)
            side_op_ranges = [
                list(range(c3 + 1, len(rnd.ops))) + list(range(0, c0)),
                list(range(c0 + 1, c1)),
                list(range(c1 + 1, c2)),
                list(range(c2 + 1, c3)),
            ]

            # Mapeamento (op_idx, sub_idx) -> (tx, ty, tangent_angle)
            pos_map: Dict[Tuple[int, int], Tuple[float, float, float]] = {}

            corner_inset = 21.0  # recuo do primeiro ponto do lado a partir do vértice

            for side_idx in range(4):
                prev_ci = (side_idx + 3) % 4
                next_ci = side_idx
                p_start = corner_coords[prev_ci]
                p_end = corner_coords[next_ci]

                dx = p_end[0] - p_start[0]
                dy = p_end[1] - p_start[1]
                side_len = math.hypot(dx, dy)
                ux, uy = dx / side_len, dy / side_len
                tang_deg = math.degrees(math.atan2(uy, ux))

                # Lista ordenada de (op_idx, sub_idx) neste lado
                side_items: List[Tuple[int, int]] = []
                # Braço de saída do canto anterior
                pre_before, pre_mid, pre_after = corner_splits[prev_ci]
                offset_after = len(pre_before) + len(pre_mid)
                for k in range(len(pre_after)):
                    side_items.append((corners[prev_ci], offset_after + k))
                # Ops internos do lado
                for oi in side_op_ranges[side_idx]:
                    for k in range(len(rnd.ops[oi].symbols)):
                        side_items.append((oi, k))
                # Braço de entrada do próximo canto
                nxt_before, _, _ = corner_splits[next_ci]
                for k in range(len(nxt_before)):
                    side_items.append((corners[next_ci], k))

                n_items = len(side_items)
                usable = side_len - 2.0 * corner_inset
                for idx_i, key in enumerate(side_items):
                    t = 0.5 if n_items == 1 else idx_i / (n_items - 1)
                    dist = corner_inset + t * usable
                    px = p_start[0] + ux * dist
                    py = p_start[1] + uy * dist
                    pos_map[key] = (px, py, tang_deg)

            # Posiciona os símbolos do miolo de cada canto (ch-2 em arco ou ponto central de inc3)
            for ci_idx, op_ci in enumerate(corners):
                before, mid, _ = corner_splits[ci_idx]
                if not mid:
                    continue
                cx_c, cy_c = corner_coords[ci_idx]
                in_dx, in_dy = corner_in_dir[ci_idx]
                out_dx, out_dy = corner_out_dir[ci_idx]
                # Ponto de entrada e saída próximos ao vértice
                p_in = (cx_c + in_dx * (corner_inset * 0.78), cy_c + in_dy * (corner_inset * 0.78))
                p_out = (cx_c + out_dx * (corner_inset * 0.78), cy_c + out_dy * (corner_inset * 0.78))
                # Vetor diagonal apontando para fora do vértice
                diag_x = math.copysign(1.0, cx_c)
                diag_y = math.copysign(1.0, cy_c)

                n_mid = len(mid)
                for k, sym in enumerate(mid):
                    sub_idx = len(before) + k
                    if n_mid == 1:
                        px = cx_c + diag_x * 3.0
                        py = cy_c + diag_y * 3.0
                        tang = math.degrees(math.atan2(p_out[1] - p_in[1], p_out[0] - p_in[0]))
                    else:
                        # Distribui em arco suave ao redor do vértice sem sobrepor elipses
                        frac = (k + 0.5) / n_mid if n_mid != 2 else (0.24 if k == 0 else 0.76)
                        apex = (cx_c + diag_x * 8.0, cy_c + diag_y * 8.0)
                        px = (1 - frac) ** 2 * p_in[0] + 2 * (1 - frac) * frac * apex[0] + frac ** 2 * p_out[0]
                        py = (1 - frac) ** 2 * p_in[1] + 2 * (1 - frac) * frac * apex[1] + frac ** 2 * p_out[1]
                        tx_v = 2 * (1 - frac) * (apex[0] - p_in[0]) + 2 * frac * (p_out[0] - apex[0])
                        ty_v = 2 * (1 - frac) * (apex[1] - p_in[1]) + 2 * frac * (p_out[1] - apex[1])
                        tang = math.degrees(math.atan2(ty_v, tx_v))
                    pos_map[(op_ci, sub_idx)] = (px, py, tang)

            # Emite os PlacedStitch na ordem exata de produção da volta
            for op_idx, (op, bases) in enumerate(zip(rnd.ops, op_bases)):
                if not op.symbols:
                    continue
                for sub_idx, sym in enumerate(op.symbols):
                    tx, ty, tang = pos_map[(op_idx, sub_idx)]
                    # Se o op consumiu 2 bases (ch-2 sp), ancora cada metade no ponto mais próximo daquele espaço
                    if len(bases) == 2 and op.is_cluster and sym != "ch":
                        # Usa o ponto médio do ch-2 sp para visual clássico de leque no espaço de correntinhas
                        mx = (bases[0][0] + bases[1][0]) / 2.0
                        my = (bases[0][1] + bases[1][1]) / 2.0
                        stitch_bases = [(mx, my)]
                    elif bases:
                        stitch_bases = bases
                    else:
                        stitch_bases = [(tx, ty)]

                    placed.append(
                        PlacedStitch(
                            symbol=sym,
                            top=(tx, ty),
                            bases=stitch_bases,
                            color=color,
                            round_num=rnd.number,
                            tangent_angle=tang,
                            is_cluster_member=op.is_cluster,
                        )
                    )
                    new_tops.append((tx, ty))

            # Badge da volta posicionado no vão entre o ponto 1 e o ponto anterior (topo central)
            if new_tops:
                first_top = new_tops[0]
                last_top = new_tops[-1]
                bx_mid = (first_top[0] + last_top[0]) / 2.0
                by_gap = first_top[1] + (dom_h * 0.45 if dom_h >= 30.0 else 11.5)
                badges.append((rnd.number, (bx_mid, by_gap), color))

        prev_tops = new_tops

    bound = max(current_radius, current_square_half) + 40.0
    return placed, badges, bound, bound


def _layout_linear(
    rounds: List[ParsedRound],
    palette: List[str],
) -> Tuple[List[PlacedStitch], List[Tuple[int, Tuple[float, float], str]], float, float]:
    """Layout linear em carreiras de ida e volta (base para cima, alternando ← e →)."""
    placed: List[PlacedStitch] = []
    badges: List[Tuple[int, Tuple[float, float], str]] = []
    prev_tops: List[Tuple[float, float]] = []

    max_sts = max((r.total_produced for r in rounds), default=10)
    col_pitch = 24.0 if max_sts <= 26 else (18.0 if max_sts <= 42 else 14.0)
    y_cursor = 0.0
    max_half_w = 120.0

    for idx_r, rnd in enumerate(rounds):
        color = palette[rnd.color_group % len(palette)]
        dom_h = _dominant_height(rnd)
        total_prod = max(1, rnd.total_produced)
        row_w = (total_prod - 1) * col_pitch
        max_half_w = max(max_half_w, row_w / 2.0 + 44.0)

        # Carreiras ímpares (0, 2, ...): direita -> esquerda (←); pares: esquerda -> direita (→)
        rtl = (idx_r % 2 == 0)
        y_top = -(y_cursor + dom_h)
        y_base = -y_cursor

        # Reordena prev_tops para corresponder à direção da nova carreira (virada de 180°)
        base_seq = list(reversed(prev_tops)) if prev_tops else []
        cursor = 0
        new_tops: List[Tuple[float, float]] = []
        prod_i = 0

        for op in rnd.ops:
            bases: List[Tuple[float, float]] = []
            if base_seq:
                for _ in range(op.consumed):
                    bases.append(base_seq[cursor % len(base_seq)])
                    cursor += 1
            if not op.symbols:
                continue
            for sym in op.symbols:
                x = (row_w / 2.0 - prod_i * col_pitch) if rtl else (-row_w / 2.0 + prod_i * col_pitch)
                stitch_bases = bases if bases else [(x, y_base)]
                placed.append(
                    PlacedStitch(
                        symbol=sym,
                        top=(x, y_top),
                        bases=stitch_bases,
                        color=color,
                        round_num=rnd.number,
                        tangent_angle=0.0,
                        is_cluster_member=op.is_cluster,
                    )
                )
                new_tops.append((x, y_top))
                prod_i += 1

        badge_x = (row_w / 2.0 + 24.0) if rtl else (-row_w / 2.0 - 24.0)
        badges.append((rnd.number, (badge_x, (y_base + y_top) / 2.0), color))
        prev_tops = new_tops
        y_cursor += dom_h + 6.0

    # Centraliza verticalmente em torno de y = 0
    y_shift = y_cursor / 2.0
    for st in placed:
        st.top = (st.top[0], st.top[1] + y_shift)
        st.bases = [(b[0], b[1] + y_shift) for b in st.bases]
    badges = [(n, (p[0], p[1] + y_shift), c) for n, p, c in badges]

    half_h = y_cursor / 2.0 + 40.0
    return placed, badges, max_half_w, half_h


def _layout_bojo(
    rounds: List[ParsedRound],
    palette: List[str],
) -> Tuple[List[PlacedStitch], List[Tuple[int, Tuple[float, float], str]], float, float]:
    """
    Layout em U horizontal para bojos de top/biquíni / meia-borboleta:
    - Espinha central de correntinhas na horizontal (x = 0 -> L_spine, y = 0)
    - Borda lateral reta alinhada à esquerda (x = 0)
    - Ápice com aumentos `(2 dc, 1 ch, 2 dc)` avançando para a direita ao longo de y = 0
    - Braço superior (y < 0) e braço inferior (y > 0) abrindo simetricamente em leque triangular
    """
    placed: List[PlacedStitch] = []
    badges: List[Tuple[int, Tuple[float, float], str]] = []

    # Determina o tamanho exato da espinha central somando os pontos consumidos antes do ápice + 1 ponta
    n_before_apex = 0
    found_apex = False
    for op in rounds[0].ops:
        if "ch" in op.symbols:
            found_apex = True
            break
        n_before_apex += op.consumed
    n_spine = max(6, n_before_apex + 1) if found_apex else max(6, rounds[0].total_produced // 2)

    spine_pitch = 13.5
    l_spine = (n_spine - 1) * spine_pitch

    # Desenha a correntinha central de fundação (espinha horizontal em y = 0)
    spine_color = palette[rounds[0].color_group % len(palette)]
    spine_pts: List[Tuple[float, float]] = []
    for i in range(n_spine):
        sx = i * spine_pitch
        spine_pts.append((sx, 0.0))
        placed.append(
            PlacedStitch(
                symbol="ch",
                top=(sx, 0.0),
                bases=[(sx, 0.0)],
                color=spine_color,
                round_num=0,
                tangent_angle=0.0,
            )
        )

    # Mapeia bases iniciais da Row 1 ao redor da espinha (braço inferior -> ponta -> braço superior)
    prev_tops: List[Tuple[float, float]] = (
        spine_pts[:-1] + [spine_pts[-1]] + list(reversed(spine_pts[:-1]))
    )

    dist_y = 0.0
    x_apex = l_spine
    max_x = l_spine
    max_y = 40.0

    for idx_r, rnd in enumerate(rounds):
        color = palette[rnd.color_group % len(palette)]
        dom_h = _dominant_height(rnd)
        step = max(22.0, dom_h * 0.78)
        dist_y += step
        x_apex += step * 0.92
        max_x = max(max_x, x_apex)
        max_y = max(max_y, dist_y)

        # Direção alternada em ida e volta:
        # idx_r par (Row 1, 3, 5...): começa embaixo à esquerda -> vai ao ápice -> volta em cima à esquerda
        # idx_r ímpar (Row 2, 4, 6...): começa em cima à esquerda -> vai ao ápice -> volta embaixo à esquerda
        start_bottom = (idx_r % 2 == 0)

        # Sequência de bases consumidas (invertida a cada carreira após Row 1 devido à virada)
        base_seq = prev_tops if idx_r == 0 else list(reversed(prev_tops))

        # Expande todos os símbolos produzidos nesta carreira junto com suas bases
        flat_items: List[Tuple[str, List[Tuple[float, float]], bool]] = []
        cursor = 0
        for op in rnd.ops:
            bases: List[Tuple[float, float]] = []
            for _ in range(op.consumed):
                bases.append(base_seq[cursor % len(base_seq)])
                cursor += 1
            for sym in op.symbols:
                flat_items.append((sym, bases, op.is_cluster))

        # Localiza o índice do ponto central do ápice (`ch`)
        apex_idx = next((i for i, (s, _, _) in enumerate(flat_items) if s == "ch"), len(flat_items) // 2)
        arm_a = flat_items[:apex_idx]
        apex_item = flat_items[apex_idx]
        arm_b = flat_items[apex_idx + 1 :]

        # Pontos extremos dos braços superior e inferior desta carreira
        p_bot_out = (0.0, dist_y)
        p_top_out = (0.0, -dist_y)
        # Recuo suave antes do ápice para os dois braços encontrarem o `ch` sem colidir
        apex_gap_x = 13.0
        apex_gap_y = 10.0
        p_bot_in = (x_apex - apex_gap_x, apex_gap_y)
        p_top_in = (x_apex - apex_gap_x, -apex_gap_y)

        new_tops: List[Tuple[float, float]] = []

        def _interp(p0: Tuple[float, float], p1: Tuple[float, float], n: int) -> List[Tuple[float, float]]:
            if n <= 0:
                return []
            if n == 1:
                return [((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0)]
            return [
                (p0[0] + (p1[0] - p0[0]) * (i / (n - 1)), p0[1] + (p1[1] - p0[1]) * (i / (n - 1)))
                for i in range(n)
            ]

        if start_bottom:
            pts_a = _interp(p_bot_out, p_bot_in, len(arm_a))
            pts_b = _interp(p_top_in, p_top_out, len(arm_b))
            badge_pos = (-22.0, dist_y - step * 0.45)
        else:
            pts_a = _interp(p_top_out, p_top_in, len(arm_a))
            pts_b = _interp(p_bot_in, p_bot_out, len(arm_b))
            badge_pos = (-22.0, -dist_y + step * 0.45)

        all_coords = pts_a + [(x_apex, 0.0)] + pts_b
        for (sym, bases, is_cl), (tx, ty) in zip(flat_items, all_coords):
            tang = 90.0 if sym == "ch" else 0.0
            placed.append(
                PlacedStitch(
                    symbol=sym,
                    top=(tx, ty),
                    bases=bases,
                    color=color,
                    round_num=rnd.number,
                    tangent_angle=tang,
                    is_cluster_member=is_cl,
                )
            )
            new_tops.append((tx, ty))

        badges.append((rnd.number, badge_pos, color))
        prev_tops = new_tops

    # Centraliza horizontalmente em torno de x = 0
    x_shift = -max_x / 2.0
    for st in placed:
        st.top = (st.top[0] + x_shift, st.top[1])
        st.bases = [(b[0] + x_shift, b[1]) for b in st.bases]
    badges = [(n, (p[0] + x_shift, p[1]), c) for n, p, c in badges]

    half_w = max_x / 2.0 + 48.0
    half_h = max_y + 42.0
    return placed, badges, half_w, half_h


def _draw_symbol_svg(st: PlacedStitch) -> str:
    """Desenha um símbolo CYC vetorial limpo entre bases e topo."""
    tx, ty = st.top
    sym = st.symbol
    col = st.color

    if sym == "ch":
        return (
            f'<ellipse cx="{tx:.1f}" cy="{ty:.1f}" rx="5.2" ry="2.7" '
            f'transform="rotate({st.tangent_angle:.1f} {tx:.1f} {ty:.1f})" '
            f'fill="#FDFCF9" stroke="{col}" stroke-width="1.8"/>'
        )

    if sym == "slst":
        return f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="3.4" fill="{col}"/>'

    # Calcula ponto médio da base (para direção da haste)
    if st.bases:
        bx = sum(p[0] for p in st.bases) / len(st.bases)
        by = sum(p[1] for p in st.bases) / len(st.bases)
    else:
        bx, by = tx, ty + 18.0

    dx, dy = tx - bx, ty - by
    length = math.hypot(dx, dy)
    if length < 1e-3:
        ux, uy = 0.0, -1.0
        length = 18.0
    else:
        ux, uy = dx / length, dy / length
    nx, ny = -uy, ux  # vetor perpendicular

    # Recua levemente a base para não colidir visualmente com o topo do ponto anterior
    base_inset = min(5.5, length * 0.22)
    b0x, b0y = bx + ux * base_inset, by + uy * base_inset

    if sym == "sc":
        parts = []
        # Em aumentos/cantos (ex.: 3 sc no mesmo ponto/espaço), desenha haste leve indicando a origem comum
        if st.is_cluster_member and length > 11.0:
            x_center_x = tx - ux * 3.5
            x_center_y = ty - uy * 3.5
            parts.append(
                f'<line x1="{b0x:.1f}" y1="{b0y:.1f}" x2="{x_center_x:.1f}" y2="{x_center_y:.1f}" '
                f'stroke="{col}" stroke-width="1.2" stroke-dasharray="2,2" opacity="0.65"/>'
            )
        # Símbolo clássico CYC do ponto baixo: cruz × sempre alinhada em 45° para consistência com a legenda
        arm = 4.1
        parts.append(
            f'<line x1="{tx - arm:.1f}" y1="{ty - arm:.1f}" x2="{tx + arm:.1f}" y2="{ty + arm:.1f}" '
            f'stroke="{col}" stroke-width="2.0" stroke-linecap="round"/>'
        )
        parts.append(
            f'<line x1="{tx - arm:.1f}" y1="{ty + arm:.1f}" x2="{tx + arm:.1f}" y2="{ty - arm:.1f}" '
            f'stroke="{col}" stroke-width="2.0" stroke-linecap="round"/>'
        )
        return "\n".join(parts)

    # Pontos com haste (hdc, dc, tr, dtr e diminuições)
    is_dec = sym.startswith("dec")
    slash_count = 0
    if sym in ("dc", "dec-dc", "dec3-dc"):
        slash_count = 1
    elif sym in ("tr", "dec-tr"):
        slash_count = 2
    elif sym == "dtr":
        slash_count = 3

    parts = []
    if is_dec and len(st.bases) >= 2:
        for p in st.bases:
            ldx, ldy = tx - p[0], ty - p[1]
            ll = max(1e-3, math.hypot(ldx, ldy))
            ibx = p[0] + (ldx / ll) * min(5.0, ll * 0.2)
            iby = p[1] + (ldy / ll) * min(5.0, ll * 0.2)
            parts.append(
                f'<line x1="{ibx:.1f}" y1="{iby:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" '
                f'stroke="{col}" stroke-width="1.8" stroke-linecap="round"/>'
            )
    else:
        parts.append(
            f'<line x1="{b0x:.1f}" y1="{b0y:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" '
            f'stroke="{col}" stroke-width="1.8" stroke-linecap="round"/>'
        )

    # Barra superior do T (para hdc, dc, tr, dtr e diminuições de pontos altos)
    if sym not in ("dec-sc", "dec3-sc"):
        bar_half = 4.6
        parts.append(
            f'<line x1="{tx - nx * bar_half:.1f}" y1="{ty - ny * bar_half:.1f}" '
            f'x2="{tx + nx * bar_half:.1f}" y2="{ty + ny * bar_half:.1f}" '
            f'stroke="{col}" stroke-width="2.0" stroke-linecap="round"/>'
        )

    # Cortes diagonais na haste (dc=1, tr=2, dtr=3)
    if slash_count > 0:
        slash_half = 4.5
        # Inclinação diagonal suave em relação à perpendicular
        sx = (nx * 0.92 + ux * 0.39) * slash_half
        sy = (ny * 0.92 + uy * 0.39) * slash_half
        for k in range(slash_count):
            frac = 0.52 + (k - (slash_count - 1) / 2.0) * 0.14
            mx = b0x + (tx - b0x) * frac
            my = b0y + (ty - b0y) * frac
            parts.append(
                f'<line x1="{mx - sx:.1f}" y1="{my - sy:.1f}" x2="{mx + sx:.1f}" y2="{my + sy:.1f}" '
                f'stroke="{col}" stroke-width="1.7" stroke-linecap="round"/>'
            )

    return "\n".join(parts)


def _draw_legend_icon(sym: str, x: float, y: float) -> str:
    col = "#2B2D2F"
    if sym == "mr":
        return (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="none" stroke="{col}" '
            f'stroke-width="1.8" stroke-dasharray="3,2"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="{col}"/>'
        )
    dummy = PlacedStitch(
        symbol=sym,
        top=(x, y - 9.0) if sym not in ("ch", "slst", "sc") else (x, y),
        bases=[(x, y + 10.0)] if not sym.startswith("dec") else [(x - 6.0, y + 10.0), (x + 6.0, y + 10.0)],
        color=col,
        round_num=0,
        tangent_angle=0.0,
    )
    return _draw_symbol_svg(dummy)


def render_svg(
    title: str,
    rounds: List[ParsedRound],
    layout_mode: str = "auto",
    palette: Optional[List[str]] = None,
) -> str:
    if not rounds:
        raise ValueError("Nenhuma volta/carreira (Rnd/Row/Carr.) encontrada na receita.")

    pal = palette or DEFAULT_PALETTE

    # Detecta layout automaticamente
    effective_layout = layout_mode
    if effective_layout == "auto":
        if all(r.is_row for r in rounds):
            effective_layout = "linear"
        elif any(_detect_four_corners(r) is not None for r in rounds):
            effective_layout = "quadrado"
        else:
            effective_layout = "circular"

    if effective_layout == "linear":
        placed, badges, half_w, half_h = _layout_linear(rounds, pal)
    elif effective_layout == "bojo":
        placed, badges, half_w, half_h = _layout_bojo(rounds, pal)
    else:
        placed, badges, half_w, half_h = _layout_radial_and_square(rounds, effective_layout, pal)

    used_symbols: List[str] = []
    if any(r.is_magic_ring for r in rounds):
        used_symbols.append("mr")
    for sym_key in ["ch", "slst", "sc", "hdc", "dc", "tr", "dtr", "dec-sc", "dec-hdc", "dec-dc", "dec-tr", "dec3-sc"]:
        if any(st.symbol == sym_key for st in placed):
            used_symbols.append(sym_key)

    sidebar_needed_h = 130.0 + len(used_symbols) * 31.0 + len(rounds) * 20.0 + 60.0
    chart_w = max(560.0, half_w * 2.0 + 30.0)
    chart_h = max(560.0, half_h * 2.0 + 30.0, sidebar_needed_h)
    sidebar_w = 345.0
    header_h = 72.0
    footer_h = 34.0

    total_w = chart_w + sidebar_w
    total_h = header_h + chart_h + footer_h
    cx = chart_w / 2.0
    cy = header_h + chart_h / 2.0

    svg_parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.0f}" height="{total_h:.0f}" '
        f'viewBox="0 0 {total_w:.0f} {total_h:.0f}">',
        "<defs>",
        "  <style>",
        '    .title { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 20px; font-weight: 700; fill: #232527; }',
        '    .subtitle { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 12px; fill: #5E646B; }',
        '    .sec-title { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 13px; font-weight: 700; fill: #232527; letter-spacing: 0.4px; }',
        '    .leg-code { font-family: "DejaVu Sans Mono", monospace; font-size: 11.5px; font-weight: 700; fill: #232527; }',
        '    .leg-desc { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 11px; fill: #4E545A; }',
        '    .badge-txt { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 10px; font-weight: 700; fill: #FFFFFF; text-anchor: middle; dominant-baseline: central; }',
        '    .footer { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 10.5px; fill: #6C727A; }',
        "  </style>",
        "</defs>",
        # Fundo geral
        f'<rect width="{total_w:.0f}" height="{total_h:.0f}" fill="#FDFCF9"/>',
        # Cabeçalho
        f'<rect x="0" y="0" width="{total_w:.0f}" height="{header_h:.0f}" fill="#F4F1EA"/>',
        f'<line x1="0" y1="{header_h:.0f}" x2="{total_w:.0f}" y2="{header_h:.0f}" stroke="#DFD9CC" stroke-width="1"/>',
        f'<text x="26" y="33" class="title">{html.escape(title)}</text>',
        f'<text x="26" y="54" class="subtitle">Gráfico Técnico Vetorial (Símbolos CYC) • Layout: {effective_layout} • {len(rounds)} voltas/carreiras</text>',
        # Painel lateral (Legenda + Voltas)
        f'<rect x="{chart_w:.0f}" y="{header_h:.0f}" width="{sidebar_w:.0f}" height="{chart_h:.0f}" fill="#F8F6F1"/>',
        f'<line x1="{chart_w:.0f}" y1="{header_h:.0f}" x2="{chart_w:.0f}" y2="{header_h + chart_h:.0f}" stroke="#DFD9CC" stroke-width="1"/>',
    ]

    # Grupo do gráfico centralizado em (cx, cy)
    svg_parts.append(f'<g transform="translate({cx:.1f}, {cy:.1f})">')

    # Se houver anel mágico na volta 1, desenha o MR central
    if rounds[0].is_magic_ring and effective_layout != "linear":
        mr_col = pal[rounds[0].color_group % len(pal)]
        svg_parts.append(
            f'<circle cx="0" cy="0" r="14" fill="none" stroke="{mr_col}" stroke-width="2.0" stroke-dasharray="4,2.5"/>'
        )
        svg_parts.append(
            f'<text x="0" y="0.5" font-family="DejaVu Sans, Arial, sans-serif" font-size="8.5" '
            f'font-weight="700" fill="{mr_col}" text-anchor="middle" dominant-baseline="central">MR</text>'
        )

    # Desenha todos os pontos em ordem de volta
    for st in placed:
        svg_parts.append(_draw_symbol_svg(st))

    # Desenha os marcadores numéricos de cada volta
    for rnum, (bx, by), bcol in badges:
        svg_parts.append(
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="7.4" fill="{bcol}" stroke="#FDFCF9" stroke-width="1.4"/>'
        )
        svg_parts.append(f'<text x="{bx:.1f}" y="{by:.1f}" class="badge-txt">{rnum}</text>')

    svg_parts.append("</g>")

    # --- Sidebar: Legenda de Símbolos ---
    sx = chart_w + 20.0
    sy = header_h + 28.0
    svg_parts.append(f'<text x="{sx:.0f}" y="{sy:.0f}" class="sec-title">LEGENDA DE SÍMBOLOS (CYC)</text>')
    sy += 24.0
    for sym_key in used_symbols:
        code, desc = LEGEND_INFO.get(sym_key, (sym_key, sym_key))
        svg_parts.append(_draw_legend_icon(sym_key, sx + 14.0, sy))
        svg_parts.append(f'<text x="{sx + 36.0:.0f}" y="{sy - 2.0:.0f}" class="leg-code">{html.escape(code)}</text>')
        svg_parts.append(f'<text x="{sx + 36.0:.0f}" y="{sy + 11.0:.0f}" class="leg-desc">{html.escape(desc)}</text>')
        sy += 31.0

    # --- Sidebar: Resumo de Voltas e Cores ---
    sy += 12.0
    svg_parts.append(f'<line x1="{sx:.0f}" y1="{sy - 10:.0f}" x2="{total_w - 20:.0f}" y2="{sy - 10:.0f}" stroke="#DFD9CC" stroke-width="1"/>')
    svg_parts.append(f'<text x="{sx:.0f}" y="{sy + 8:.0f}" class="sec-title">VOLTAS E CONTAGEM</text>')
    sy += 28.0
    for rnd in rounds:
        col = pal[rnd.color_group % len(pal)]
        svg_parts.append(f'<circle cx="{sx + 7:.0f}" cy="{sy - 4:.0f}" r="5.5" fill="{col}"/>')
        info_txt = f"{rnd.label}: {rnd.total_produced} sts"
        svg_parts.append(f'<text x="{sx + 20:.0f}" y="{sy:.0f}" class="leg-code">{html.escape(info_txt)}</text>')
        # Subtítulo curto de cor quando muda
        short_lbl = rnd.color_label
        if len(short_lbl) > 26:
            short_lbl = short_lbl[:25] + "…"
        svg_parts.append(f'<text x="{sx + 132:.0f}" y="{sy:.0f}" class="leg-desc">{html.escape(short_lbl)}</text>')
        sy += 20.0

    # Nota de direção
    sy += 10.0
    if effective_layout == "bojo":
        svg_parts.append(f'<text x="{sx:.0f}" y="{sy:.0f}" class="leg-desc">Sentido: ida e volta em U ao redor da correntinha.</text>')
        svg_parts.append(f'<text x="{sx:.0f}" y="{sy + 15:.0f}" class="leg-desc">Borda reta (esq.) = lateral; ponta (dir.) = centro.</text>')
    elif effective_layout != "linear":
        svg_parts.append(f'<text x="{sx:.0f}" y="{sy:.0f}" class="leg-desc">Sentido: anti-horário (padrão destro).</text>')
        svg_parts.append(f'<text x="{sx:.0f}" y="{sy + 15:.0f}" class="leg-desc">Início de cada volta: topo central (12h).</text>')
    else:
        svg_parts.append(f'<text x="{sx:.0f}" y="{sy:.0f}" class="leg-desc">Sentido: ida e volta (ímpar ←, par →).</text>')

    # Rodapé
    svg_parts.append(
        f'<line x1="0" y1="{total_h - footer_h:.0f}" x2="{total_w:.0f}" y2="{total_h - footer_h:.0f}" stroke="#DFD9CC" stroke-width="1"/>'
    )
    svg_parts.append(
        f'<text x="26" y="{total_h - 12:.0f}" class="footer">'
        f'Gerado por croche-ai (gerador_grafico_croche.py) • Contagens sincronizadas com a receita auditada.'
        f"</text>"
    )

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def export_png(svg_path: Path, png_path: Path, scale: float = 2.0) -> None:
    """Converte SVG em PNG usando rsvg-convert ou inkscape (se disponíveis no sistema)."""
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        subprocess.run(
            [rsvg, "-z", str(scale), "-o", str(png_path), str(svg_path)],
            check=True,
        )
        return
    inkscape = shutil.which("inkscape")
    if inkscape:
        subprocess.run(
            [inkscape, str(svg_path), "--export-type=png", f"--export-filename={png_path}"],
            check=True,
        )
        return
    raise RuntimeError("Nem `rsvg-convert` nem `inkscape` foram encontrados no sistema para exportar PNG.")


def build_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gera gráfico vetorial (SVG/PNG) de crochê com símbolos CYC a partir de uma receita (.md/.txt)."
    )
    parser.add_argument("receita", type=Path, help="Caminho do arquivo de receita (.md ou .txt)")
    parser.add_argument(
        "-o",
        "--saida",
        type=Path,
        default=None,
        help="Caminho do arquivo SVG de saída (padrão: mesmo nome da receita com extensão .svg)",
    )
    parser.add_argument(
        "--layout",
        choices=["auto", "circular", "quadrado", "linear", "bojo"],
        default="auto",
        help="Modo de disposição geométrica (padrão: auto)",
    )
    parser.add_argument(
        "--parte",
        type=str,
        default=None,
        help="Filtra apenas uma parte específica da receita pelo subtítulo (ex.: 'Parte 1')",
    )
    parser.add_argument(
        "--max-carreiras",
        type=int,
        default=None,
        help="Limita o número de voltas/carreiras desenhadas (útil para omitir repetições longas de alças)",
    )
    parser.add_argument(
        "--cores",
        type=str,
        default=None,
        help="Lista de cores hex separadas por vírgula (ex.: '#C25E60,#A8844A,#4B7B65')",
    )
    parser.add_argument(
        "--titulo",
        type=str,
        default=None,
        help="Sobrescreve o título exibido no topo do gráfico",
    )
    parser.add_argument(
        "--png",
        action="store_true",
        help="Também exporta uma versão PNG de alta resolução ao lado do SVG",
    )
    return parser


def main() -> None:
    parser = build_cli()
    args = parser.parse_args()

    if not args.receita.exists():
        print(f"Erro: arquivo de receita não encontrado em {args.receita}", file=sys.stderr)
        sys.exit(1)

    text = args.receita.read_text(encoding="utf-8")
    parsed_title, rounds = parse_recipe_file(text)
    if args.parte:
        termo = args.parte.strip().lower()
        rounds = [r for r in rounds if termo in r.part_heading.lower()]
        if not rounds:
            print(f"Erro: nenhuma carreira encontrada para o filtro --parte '{args.parte}'.", file=sys.stderr)
            sys.exit(1)
        # Reindexa grupos de cor a partir de 0 para o recorte
        seen_groups: Dict[int, int] = {}
        for r in rounds:
            if r.color_group not in seen_groups:
                seen_groups[r.color_group] = len(seen_groups)
            r.color_group = seen_groups[r.color_group]

    if args.max_carreiras and args.max_carreiras > 0:
        rounds = rounds[: args.max_carreiras]

    title = args.titulo or parsed_title

    palette = None
    if args.cores:
        palette = [c.strip() for c in args.cores.split(",") if c.strip()]

    svg_content = render_svg(title=title, rounds=rounds, layout_mode=args.layout, palette=palette)

    out_svg = args.saida or args.receita.with_suffix(".svg")
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text(svg_content, encoding="utf-8")
    print(f"[OK] Gráfico SVG gerado em: {out_svg} ({len(rounds)} voltas/carreiras)")

    if args.png:
        out_png = out_svg.with_suffix(".png")
        export_png(out_svg, out_png)
        print(f"[OK] Gráfico PNG exportado em: {out_png}")


if __name__ == "__main__":
    main()
