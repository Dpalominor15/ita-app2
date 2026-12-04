"""Repetibilidad del ITA y umbrales de calidad a partir de los CSV de la app ITA Piel.

Uso:  python repetibilidad.py ita_participantes_*.csv [ita_sesiones_*.csv]
      python repetibilidad.py --test

Mediciones repetidas: el mismo ID base (P-001, P-001-R2, P-001-R3…) es la misma persona.

Qué calcula (Bland y Altman 1996, BMJ 313:744, "Measurement error"):
- Sw: desviación estándar intra-sujeto del ITA medio entre repeticiones (agrupada).
- CR = 2,77·Sw: coeficiente de repetibilidad; dos mediciones de la misma persona difieren menos
  que CR en el 95 % de los casos.
- Con 2 personas no se reporta ICC: la varianza entre sujetos no es estimable con n = 2.
- Concordancia exacta de Fitzpatrick y Monk entre repeticiones.
- Umbrales sugeridos: percentil 95 de ITA_sd (variabilidad entre fotos) y de |card_ratio_rel|
  (tolerancia de la tarjeta), solo sobre registros sin alertas bloqueantes.
"""
import csv
import math
import re
import sys
from collections import defaultdict


def base_id(pid):
    return re.sub(r'-R\d+$', '', pid.strip(), flags=re.I).upper()


def fnum(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def pct(values, p):
    v = sorted(values)
    if not v:
        return None
    k = (len(v) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def within_sd(groups):
    """Sw agrupada: sqrt(sum de (n_i-1)·s_i² / sum de (n_i-1)), solo grupos con n_i ≥ 2."""
    num = den = 0.0
    for vals in groups.values():
        n = len(vals)
        if n < 2:
            continue
        m = sum(vals) / n
        num += sum((x - m) ** 2 for x in vals)
        den += n - 1
    return math.sqrt(num / den) if den else None, int(den)


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def analyze(rows):
    out = {}
    valid = [r for r in rows if fnum(r.get('ITA_mean')) is not None
             and fnum(r.get('L_mean')) is not None and fnum(r['L_mean']) <= 100]
    out['excluidos_L_fuera_de_rango'] = [r['participant_id'] for r in rows if r not in valid]
    groups = defaultdict(list)
    for r in valid:
        groups[base_id(r['participant_id'])].append(fnum(r['ITA_mean']))
    sw, gl = within_sd(groups)
    out['Sw_ITA'] = sw
    out['CR_ITA'] = 2.77 * sw if sw is not None else None
    out['gl'] = gl
    out['personas_repetidas'] = {k: v for k, v in groups.items() if len(v) > 1}
    for col in ('fitz_type', 'monk_mst'):
        g = defaultdict(list)
        for r in rows:
            g[base_id(r['participant_id'])].append(r.get(col, ''))
        rep = [v for v in g.values() if len(v) > 1]
        out[f'concordancia_{col}'] = (sum(len(set(v)) == 1 for v in rep), len(rep))
    sds = [fnum(r.get('ITA_sd')) for r in valid if fnum(r.get('ITA_sd')) is not None]
    out['p95_ITA_sd'] = pct(sds, 0.95)
    ratios = [abs(fnum(r.get('card_ratio_rel_max'))) for r in valid if fnum(r.get('card_ratio_rel_max')) is not None]
    out['p95_card_ratio_rel'] = pct(ratios, 0.95)
    return out


def report(out, sessions=None):
    f = lambda v, d=2: '—' if v is None else f'{v:.{d}f}'
    print(f"Registros excluidos por L* > 100 (tarjeta mal calibrada): {out['excluidos_L_fuera_de_rango'] or 'ninguno'}")
    print(f"Personas con repeticiones: {len(out['personas_repetidas'])}")
    for k, v in out['personas_repetidas'].items():
        print(f"  {k}: ITA = {', '.join(f(x, 1) for x in v)}")
    print(f"Sw del ITA = {f(out['Sw_ITA'])}° ({out['gl']} g.l.) · CR = 2,77·Sw = {f(out['CR_ITA'])}°")
    for col in ('fitz_type', 'monk_mst'):
        a, n = out[f'concordancia_{col}']
        print(f"Concordancia exacta {col} entre repeticiones: {a}/{n}")
    print(f"Umbral sugerido variabilidad_alta (p95 de ITA_sd): {f(out['p95_ITA_sd'])}° (actual 3°)")
    print(f"Tolerancia sugerida de la tarjeta (p95 |card_ratio_rel|): {f(out['p95_card_ratio_rel'], 3)} (app: 0,25)")
    if sessions:
        rr = [fnum(s.get('card_ratio_rel')) for s in sessions if fnum(s.get('card_ratio_rel')) is not None]
        if rr:
            m = sum(rr) / len(rr)
            sd = math.sqrt(sum((x - m) ** 2 for x in rr) / (len(rr) - 1)) if len(rr) > 1 else None
            print(f"Sesiones: card_ratio_rel media {f(m, 3)}, DE {f(sd, 3)} (estabilidad de la curva de tono entre días)")
        else:
            print('Sesiones: sin card_ratio_rel (CSV anterior a la v1.2.0)')
    if out['gl'] < 10:
        print('AVISO: menos de 10 grados de libertad; Sw es muy impreciso. Haz al menos 5–6 repeticiones por persona.')


def _test():
    rows = [
        {'participant_id': 'P-001', 'ITA_mean': '40', 'L_mean': '65', 'ITA_sd': '1', 'fitz_type': 'III', 'monk_mst': '4'},
        {'participant_id': 'P-001-R2', 'ITA_mean': '42', 'L_mean': '66', 'ITA_sd': '2', 'fitz_type': 'III', 'monk_mst': '5'},
        {'participant_id': 'P-002', 'ITA_mean': '10', 'L_mean': '50', 'ITA_sd': '1', 'fitz_type': 'IV', 'monk_mst': '6'},
        {'participant_id': 'P-002-R2', 'ITA_mean': '14', 'L_mean': '52', 'ITA_sd': '3', 'fitz_type': 'IV', 'monk_mst': '6'},
        {'participant_id': 'P-003', 'ITA_mean': '57', 'L_mean': '112', 'ITA_sd': '1', 'fitz_type': 'IV', 'monk_mst': '5'},
    ]
    o = analyze(rows)
    # Sw² = ((1²+1²) + (2²+2²)) / 2 = 5
    assert abs(o['Sw_ITA'] - math.sqrt(5)) < 1e-9, o['Sw_ITA']
    assert o['excluidos_L_fuera_de_rango'] == ['P-003']
    assert o['concordancia_fitz_type'] == (2, 2) and o['concordancia_monk_mst'] == (1, 2)
    assert base_id('p-007-r3') == 'P-007'
    print('test ok')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1:] == ['--test']:
        _test()
        sys.exit()
    if not sys.argv[1:]:
        sys.exit(__doc__)
    rows = read(sys.argv[1])
    ses = read(sys.argv[2]) if len(sys.argv) > 2 else None
    report(analyze(rows), ses)
