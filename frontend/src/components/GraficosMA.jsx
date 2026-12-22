import { useState } from 'react';

const CORES = ['#cc1414', '#2f6f9f', '#d98a1c', '#4f8a5b', '#7a5ea8', '#8a8082'];

export function GraficoPizza({ dados = [], rotuloCentro = 'total' }) {
  const [ativo, setAtivo] = useState(null);
  let rows = dados.filter((r) => r.valor > 0).sort((a, b) => b.valor - a.valor);
  if (rows.length > 6) {
    const outras = rows.slice(5).reduce((a, r) => a + r.valor, 0);
    rows = rows.slice(0, 5).concat([{ label: 'Outras', valor: outras }]);
  }
  const total = rows.reduce((a, r) => a + r.valor, 0) || 1;

  let a0 = -Math.PI / 2;
  const R = 82;
  const r = 48;
  const pt = (a, q) => `${(100 + q * Math.cos(a)).toFixed(2)} ${(100 + q * Math.sin(a)).toFixed(2)}`;

  const fatias = rows.map((item, i) => {
    const da = (item.valor / total) * 2 * Math.PI;
    const a1 = a0 + Math.max(da - 0.0001, 0.001);
    const big = da > Math.PI ? 1 : 0;
    const d = `M${pt(a0, R)}A${R} ${R} 0 ${big} 1 ${pt(a1, R)}L${pt(a1, r)}A${r} ${r} 0 ${big} 0 ${pt(a0, r)}Z`;
    a0 += da;
    return { ...item, d, cor: CORES[i % CORES.length], pct: Math.round((item.valor / total) * 100) };
  });

  const foco = ativo !== null ? fatias[ativo] : null;

  return (
    <div className="pz grid grid-cols-1 sm:grid-cols-[165px_1fr] gap-4 items-center">
      <svg viewBox="0 0 200 200" className="w-full max-w-[170px] mx-auto" role="img" aria-label="Gráfico de pizza">
        {fatias.map((f, i) => (
          <path
            key={f.label}
            d={f.d}
            fill={f.cor}
            onMouseEnter={() => setAtivo(i)}
            onMouseLeave={() => setAtivo(null)}
          >
            <title>{`${f.label}: ${f.valor} (${f.pct}%)`}</title>
          </path>
        ))}
        <text x="100" y="97" textAnchor="middle" className="font-serif-ma font-semibold text-[26px]" fill="var(--fg)">
          {foco ? foco.valor : total}
        </text>
        <text x="100" y="116" textAnchor="middle" className="text-[11px]" fill="var(--muted)">
          {foco ? `${foco.pct}%` : rotuloCentro}
        </text>
      </svg>

      <ul className="space-y-1.5 text-xs">
        {fatias.map((f, i) => (
          <li
            key={f.label}
            onMouseEnter={() => setAtivo(i)}
            onMouseLeave={() => setAtivo(null)}
            className={`grid grid-cols-[12px_1fr_auto] gap-2 items-center px-1.5 py-0.5 rounded transition ${
              ativo === i ? 'bg-[var(--surface-2)]' : ''
            }`}
          >
            <i className="w-3 h-3 rounded-sm block" style={{ background: f.cor }} />
            <span className="truncate">{f.label}</span>
            <b className="tabular-nums whitespace-nowrap">
              {f.valor} · {f.pct}%
            </b>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function GraficoCurva({ labels = [], series = [] }) {
  const W = 560;
  const H = 215;
  const L = 36;
  const Rt = 16;
  const Tp = 18;
  const B = 30;
  const mx = Math.max(1, ...series.flatMap((s) => s.valores));
  const X = (i) => L + (labels.length > 1 ? i / (labels.length - 1) : 0.5) * (W - L - Rt);
  const Y = (v) => Tp + (1 - v / mx) * (H - Tp - B);
  const ticks = [0, 0.5, 1].map((f) => Math.round(mx * f));

  const smooth = (pts) =>
    pts
      .map((q, i) => {
        if (!i) return `M${q[0]} ${q[1]}`;
        const o = pts[i - 1];
        const cx = ((o[0] + q[0]) / 2).toFixed(1);
        return `C${cx} ${o[1]} ${cx} ${q[1]} ${q[0]} ${q[1]}`;
      })
      .join('');

  return (
    <div className="space-y-2">
      {series.length > 1 && (
        <div className="flex flex-wrap gap-4 text-xs text-ma-muted">
          {series.map((s, k) => (
            <span key={s.nome} className="inline-flex items-center gap-1.5">
              <i className="w-2.5 h-2.5 rounded-xs inline-block" style={{ background: CORES[k % CORES.length] }} />
              {s.nome}
            </span>
          ))}
        </div>
      )}
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-auto" role="img" aria-label="Gráfico de curva">
        {ticks.map((v) => (
          <g key={v}>
            <line x1={L} x2={W - Rt} y1={Y(v)} y2={Y(v)} stroke="var(--line)" strokeWidth="1" />
            <text x={L - 6} y={Y(v) + 4} textAnchor="end" fontSize="11" fill="var(--muted)">
              {v}
            </text>
          </g>
        ))}
        {labels.map((lb, i) => (
          <text key={lb + i} x={X(i)} y={H - 8} textAnchor="middle" fontSize="11" fill="var(--muted)">
            {lb}
          </text>
        ))}
        {series.map((s, k) => {
          const cor = CORES[k % CORES.length];
          const pts = s.valores.map((v, i) => [+X(i).toFixed(1), +Y(v).toFixed(1)]);
          const path = smooth(pts);
          const area = `${path} L${pts[pts.length - 1][0]} ${H - B} L${pts[0][0]} ${H - B} Z`;
          return (
            <g key={s.nome}>
              {k === 0 && <path d={area} fill={cor} opacity="0.10" />}
              <path d={path} fill="none" stroke={cor} strokeWidth="2.5" />
              {pts.map((q, i) => (
                <circle key={i} cx={q[0]} cy={q[1]} r="4.5" fill={cor} stroke="var(--bg)" strokeWidth="2">
                  <title>{`${s.nome} · ${labels[i]}: ${s.valores[i]}`}</title>
                </circle>
              ))}
              <text x={pts[pts.length - 1][0]} y={pts[pts.length - 1][1] - 9} textAnchor="end" fontSize="12" fontWeight="700" fill="var(--fg)">
                {s.valores[s.valores.length - 1]}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function GraficoBarrasHorizontais({ linhas = [], legendaA = '', legendaB = '' }) {
  const mx = Math.max(1, ...linhas.map((r) => (r.v || 0) + (r.v2 || 0)));
  return (
    <div className="space-y-2">
      {legendaA && (
        <div className="flex gap-4 text-xs text-ma-muted">
          <span className="inline-flex items-center gap-1.5">
            <i className="w-2.5 h-2.5 rounded-xs bg-ma-brand inline-block" /> {legendaA}
          </span>
          {legendaB && (
            <span className="inline-flex items-center gap-1.5">
              <i className="w-2.5 h-2.5 rounded-xs bg-[var(--muted)] inline-block" /> {legendaB}
            </span>
          )}
        </div>
      )}
      <div className="space-y-1.5">
        {linhas.map((r) => (
          <div
            key={r.label}
            title={`${r.label}: ${r.texto || r.v + (r.v2 || 0)}`}
            className="grid grid-cols-[minmax(110px,40%)_1fr_auto] gap-2.5 items-center text-xs px-1.5 py-1 rounded-md hover:bg-[var(--surface-2)] transition"
          >
            <span className="truncate font-medium">{r.label}</span>
            <span className="flex gap-0.5 h-3">
              {r.v > 0 && (
                <i
                  className="block h-3 rounded-r bg-ma-brand transition-all"
                  style={{ width: `${(r.v / mx) * 100}%`, minWidth: '3px' }}
                />
              )}
              {r.v2 > 0 && (
                <i
                  className="block h-3 rounded-r bg-[var(--muted)] transition-all"
                  style={{ width: `${(r.v2 / mx) * 100}%`, minWidth: '3px' }}
                />
              )}
            </span>
            <b className="tabular-nums whitespace-nowrap">{r.texto || r.v + (r.v2 || 0)}</b>
          </div>
        ))}
      </div>
    </div>
  );
}

export function GraficoColunas({ dados = [], cor = '#cc1414' }) {
  const mx = Math.max(1, ...dados.map((d) => d.valor || 0));
  return (
    <div className="flex items-end gap-2.5 h-36 pt-5 px-1">
      {dados.map((d) => {
        const h = Math.max(6, Math.round(((d.valor || 0) / mx) * 96));
        return (
          <div key={d.label} className="flex-1 flex flex-col items-center gap-1 group" title={`${d.label}: ${d.valor}`}>
            <b className="text-xs tabular-nums group-hover:text-ma-brand transition">{d.valor}</b>
            <div
              className="w-full max-w-11 rounded-t-md transition-all group-hover:brightness-110"
              style={{ height: `${h}px`, background: d.cor || cor }}
            />
            <span className="text-[11px] text-ma-muted truncate max-w-full">{d.label}</span>
          </div>
        );
      })}
    </div>
  );
}

export function GraficoGauge({ percentual = 0, titulo = '', detalhe = '' }) {
  const pct = Math.max(0, Math.min(100, Math.round(percentual)));
  const r = 64;
  const circ = Math.PI * r;
  const dash = (pct / 100) * circ;
  const cor = pct >= 80 ? '#1f7a4a' : pct >= 55 ? '#d98a1c' : '#cc1414';

  return (
    <div className="flex flex-col items-center text-center">
      <svg viewBox="0 0 160 95" className="w-40 h-auto" role="img" aria-label={`${titulo}: ${pct}%`}>
        <path d="M16 84 A64 64 0 0 1 144 84" fill="none" stroke="var(--surface-2)" strokeWidth="14" strokeLinecap="round" />
        <path
          d="M16 84 A64 64 0 0 1 144 84"
          fill="none"
          stroke={cor}
          strokeWidth="14"
          strokeLinecap="round"
          strokeDasharray={`${dash} ${circ}`}
        />
        <text x="80" y="76" textAnchor="middle" className="font-serif-ma font-semibold text-[26px]" fill="var(--fg)">
          {pct}%
        </text>
      </svg>
      <div className="text-sm font-semibold -mt-1">{titulo}</div>
      {detalhe && <div className="text-xs text-ma-muted">{detalhe}</div>}
    </div>
  );
}