import { useEffect, useState } from 'react';
import { apiFetch } from '../api';

const ITENS_COMPLIANCE = [
  ['Sigilo', 'Pastas de clientes só com quem trabalha no caso', 'Dr. Max'],
  ['Sigilo', 'Senhas no gerenciador do escritório, nunca em planilha ou portal', 'Lucas'],
  ['Acessos', 'Revisão mensal de quem acessa Juridiq, Drive e PJe', 'Lucas'],
  ['Acessos', 'Desligamento: acessos cortados no mesmo dia', 'Lucas'],
  ['LGPD', 'Gravação de atendimento só com autorização do cliente registrada', 'Gilberto'],
  ['LGPD', 'Compartilhar com parceiro só com autorização do cliente', 'Gilberto'],
  ['LGPD', 'Dados pessoais fora de grupos de WhatsApp pessoais', 'Lara'],
  ['LGPD', 'Portal interno nunca publicado em link aberto', 'Dr. Max'],
  ['OAB', 'Publicidade dentro do Provimento da OAB (sem promessa de resultado)', 'Thiago'],
  ['OAB', 'Nada de captação: sem honorário ou "não precisa pagar nada" na consulta', 'Gilberto'],
  ['Processos', 'Decisão desfavorável só vai ao cliente depois de alinhada com o CEO', 'Lara'],
  ['Processos', 'Valores e alvarás validados pelo Lucas antes de comunicar', 'Lucas'],
  ['Processos', 'Peça sai limpa, sem observação de IA', 'Marcus'],
  ['Segurança', 'Certificado digital só no computador autorizado', 'Gabriel'],
];

export default function CompliancePage({ sessao }) {
  const [registros, setRegistros] = useState([]);

  async function carregar() {
    const data = await apiFetch('/privado/banco/compliance.json');
    setRegistros(data || []);
  }

  useEffect(() => {
    carregar();
  }, []);

  async function conferir(idx) {
    await apiFetch('/banco?nome=compliance', {
      method: 'POST',
      body: { item: idx, ok: true, pessoa: sessao.nome },
    });
    await carregar();
  }

  const ultimoPorItem = (idx) =>
    registros.filter((r) => r.item === idx).sort((a, b) => (a.criado_em || '').localeCompare(b.criado_em || '')).pop();

  const totalOk = ITENS_COMPLIANCE.filter((_, i) => ultimoPorItem(i)?.ok).length;
  const grupos = [...new Set(ITENS_COMPLIANCE.map((c) => c[0]))];

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-ma-line bg-ma-surface p-4 flex items-center justify-between">
        <div>
          <div className="text-2xl font-bold">
            {totalOk} / {ITENS_COMPLIANCE.length}
          </div>
          <div className="text-xs text-ma-muted">itens conferidos com registro em auditoria</div>
        </div>
      </div>

      {grupos.map((g) => (
        <section key={g} className="rounded-xl border border-ma-line bg-white p-4 space-y-2">
          <h2 className="font-semibold text-base">{g}</h2>
          <ul className="divide-y divide-ma-line/60">
            {ITENS_COMPLIANCE.map((c, idx) => {
              if (c[0] !== g) return null;
              const ult = ultimoPorItem(idx);
              return (
                <li key={idx} className="py-2.5 flex flex-wrap items-center justify-between gap-2 text-sm">
                  <div>
                    <span
                      className={`inline-block mr-2 px-2 py-0.5 rounded-full text-xs font-semibold ${
                        ult?.ok ? 'bg-emerald-100 text-emerald-800' : 'bg-ma-surface text-ma-muted'
                      }`}
                    >
                      {ult?.ok ? `conferido em ${ult.criado_em.replace('T', ' ')}` : 'a conferir'}
                    </span>
                    <span className="font-medium">{c[1]}</span>
                    <span className="text-xs text-ma-muted ml-2">
                      · Resp.: {c[2]}
                      {ult?.pessoa ? ` · Último: ${ult.pessoa}` : ''}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => conferir(idx)}
                    className="px-3 py-1 rounded-full border border-ma-line text-xs hover:border-ma-brand cursor-pointer"
                  >
                    Conferi
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </div>
  );
}