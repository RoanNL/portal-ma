import { useState } from 'react';

const PRINC = [
  ['Ninguém sai da reunião sem dono e sem data.', 'Todo item crítico termina com um nome e um dia.'],
  ['O cliente é um trabalhador esperando uma resposta.', 'Atrás de cada número de processo tem uma pessoa.'],
  ['Erro se mostra cedo.', 'Quem avisa do problema ajuda; quem esconde atrasa todo mundo.'],
  ['Um de cada vez, até o fim.', 'Terminar vale mais do que começar três.'],
  ['Prazo é palavra dada.', 'A meta é entregar dois dias antes do fatal.'],
  ['Quem ensina, cresce.', 'Todo dia alguém mostra em dois minutos uma coisa que aprendeu.'],
  ['Fazemos justiça com método.', 'Padrão do escritório primeiro, estilo pessoal depois.'],
];

const COORDS = [
  {
    n: 'Coordenação jurídica geral',
    p: 'Dr. Marcus',
    f: 'Conduz a daily, responde pela qualidade técnica das peças, distribui e revisa; recebe as dúvidas de prazo junto com o CEO.',
    set: [
      { n: 'Prazos e Memoriais', p: [['Dr. Marcus', 'líder interino e revisão técnica'], ['Dra. Yasmin', 'advogada (Prazos e Execuções)'], ['Luana, Ítalo, Rutielen, Ana Clara e Maria Laura', 'estagiários: revisão do rascunho do Claude']] },
      { n: 'Execuções e Cálculos', p: [['Dr. Matheus Lima Pereira', 'advogado do setor: distribui, revisa e corrige'], ['Antonio Jorge', 'Execuções'], ['Luiz Fernando e Lucas Vinicius', 'estagiários: primeira revisão das peças do Claude']] },
      { n: 'Iniciais', p: [['Beatriz Cardoso', 'diretora (líder) do setor'], ['Maria Eduarda (Duda), Ana Emília e Kelly', 'estagiárias']] },
      { n: 'Acordos', p: [['Dr. Marcus', 'advogado de acordos, provisoriamente'], ['Dr. Maximiliano', 'acordos estratégicos e OK final de valores']] },
    ],
  },
  {
    n: 'Coordenação de Controladoria e Sucesso do Cliente',
    p: 'Dra. Lara',
    f: 'Valida os cards do Claude até as 9h, protocola, confere e dá baixa; responde pelas INF.',
    set: [
      { n: 'Controladoria', p: [['Dra. Lara', 'coordenadora'], ['Dra. Alice', 'controller assistente: conferência e validação dos cards']] },
      { n: 'Sucesso do Cliente', p: [['Dra. Lara', 'coordenadora'], ['Andréa', 'atendimento, acolhimento e avisos'], ['César', 'apoio comercial e frente INSS']] },
    ],
  },
  {
    n: 'Coordenação Administrativo-Financeira',
    p: 'Lucas',
    f: 'Contas a pagar e receber, repasse ao cliente, régua dos acordos, fechamento do mês e gestão de pessoas.',
    set: [{ n: 'Financeiro e Administrativo', p: [['Lucas', 'coordenador'], ['Andréa e secretárias remotas', 'apoio no setor'], ['Dr. Maximiliano', 'aprova pagamentos (quintas) e fechamento']] }],
  },
  {
    n: 'Coordenação de Marketing',
    p: 'Thiago',
    f: 'Calendário editorial, aprovação dos roteiros, gravações, publicação, métricas e gestão da agência.',
    set: [{ n: 'Marketing', p: [['Thiago', 'coordenador'], ['Agência', 'edição e tráfego'], ['Dr. Maximiliano', 'grava, aprova Reels e carrossel']] }],
  },
  {
    n: 'Coordenação Comercial',
    p: 'Gilberto',
    f: 'Head comercial: responde pela meta, acumula SDR e revisa a passagem de bastão (CHECK 3).',
    set: [{ n: 'Comercial', p: [['Gilberto', 'head comercial e SDR'], ['Beatriz', 'closer (CHECK 2)'], ['César', 'canal presencial e indicações'], ['Nilton e Michele', 'equipe comercial']] }],
  },
];

const FLUXO_GERAL = [
  ['Atração', 'Marketing (Thiago e CEO)', 'Conteúdo, anúncios e indicações trazem o cliente.', 'Radar 7h · Roteiros seg 8h · Carrossel dom 18h'],
  ['Atendimento e qualificação', 'Comercial (SDR)', 'Primeiro atendimento, qualificação humana (CHECK 1) e agendamento.', ''],
  ['Fechamento e validação', 'Comercial (Beatriz)', 'Contrato, revisão do relatório de fatos e outros direitos (CHECK 2).', 'Proposta de honorários'],
  ['Documentos e bastão', 'Comercial → Iniciais', 'Pasta completa e card da inicial (CHECK 3).', 'Triagem documental'],
  ['Petição inicial', 'Iniciais (Beatriz)', 'O Claude faz a peça; equipe revisa e salva _rev; CEO autoriza.', 'Peças 7h · Aprender com _rev'],
  ['Cadastro e protocolo', 'Controladoria (Lara e Alice)', 'Rascunho no PJe; o protocolo é sempre humano.', 'Cadastro PJe via Jurisync 15h'],
  ['Acompanhamento diário', 'Controladoria', 'Leitura das publicações, cards validados até 9h e distribuição.', 'Controladoria diária 7h20'],
  ['Prazos e audiências', 'Prazos e Audiências', 'Rascunho, revisão estagiário, revisão técnica e protocolo D-2.', 'Peças da semana · Régua 8h'],
  ['Acordos', 'Acordos e CEO', 'Negociação, OK final do CEO, minuta e homologação.', 'Acordos da semana seg 10h'],
  ['Execução e valores', 'Execuções e Cálculos', 'Liquidação no PJe-Calc, incontroverso e alvará.', 'Execuções semanal seg 6h40'],
  ['Financeiro e repasse', 'Financeiro (Lucas)', 'Recebimento, repasse (CHECK REPASSE) e fechamento.', 'Fechamento dia 25'],
  ['Cliente informado', 'Sucesso do Cliente', 'Cada andamento vira aviso; envio sempre por pessoa.', 'INF · Atualização bimestral'],
];

const MARCOS_METODO = [
  ['1. Chegada', 'Pedir o benefício no INSS. Se houve dispensa, pedir dentro do aviso prévio, para suspender o contrato.'],
  ['2. Ação trabalhista', 'Pedir a reintegração em liminar. Negada: mandado de segurança.'],
  ['3. Benefício concedido', 'Pedir de novo a reintegração. Negada: mandado de segurança.'],
  ['4. Laudo favorável', 'Pedir de novo a reintegração. Não juntar o laudo do INSS: ele trata a incapacidade como temporária e enfraquece o laudo judicial.'],
  ['5. Laudo desfavorável', 'Juntar o laudo do INSS como prova, quando ele for melhor ou igual ao judicial.'],
  ['6. Antes do laudo', 'O laudo do INSS pode ser juntado para provar que houve benefício.'],
  ['7. Instrução', 'Conferir 30 e 15 dias antes se a prova do INSS foi pedida e juntada. Depois da instrução, o documento não entra mais.'],
];

export default function EscritorioPage({ abaInicial = 'escritorio' }) {
  const [aba, setAba] = useState(abaInicial);
  const principio = PRINC[Math.floor(Date.now() / 864e5) % PRINC.length];

  return (
    <div className="space-y-5">
      {/* Hero oficial com Emblema */}
      <div className="ma-hero">
        <span className="emb" role="img" aria-label="Emblema Maximiliano Ataíde" />
        <div>
          <h2 className="font-serif-ma text-3xl md:text-4xl font-semibold leading-tight m-0">
            Portal <span className="text-ma-brand">MA</span>
          </h2>
          <p className="text-xs md:text-sm uppercase tracking-wider text-ma-muted mt-1.5">
            Maximiliano Ataíde · Advocacia Individual e Coletiva · Gestão estratégica
          </p>
        </div>
      </div>

      {/* Ritual da reunião de 15 min */}
      <div className="ma-ritual grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <div className="text-[11px] uppercase tracking-widest opacity-70">Princípio do dia</div>
          <blockquote className="font-serif-ma text-xl md:text-2xl leading-snug mt-1.5">
            {principio[0]}
          </blockquote>
          <div className="text-xs opacity-80 mt-2">{principio[1]}</div>
        </div>
        <div>
          <div className="text-[11px] uppercase tracking-widest opacity-70">Ritual da reunião · 15 minutos</div>
          <ol className="list-decimal pl-5 text-xs md:text-sm space-y-1 mt-1.5">
            <li><b>Abertura (1 min):</b> alguém lê o princípio do dia.</li>
            <li><b>Ontem (4 min):</b> o que foi entregue e o que ficou.</li>
            <li><b>Hoje (6 min):</b> os itens críticos, cada um com dono.</li>
            <li><b>Impedimentos (2 min):</b> o que trava e quem destrava.</li>
            <li><b>Reconhecimento (2 min):</b> um nome e o motivo.</li>
          </ol>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          ['escritorio', 'Organograma e Fluxograma'],
          ['metodo', 'Método MA (Doença ocupacional e Acidente)'],
        ].map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setAba(id)}
            className={`px-4 py-1.5 rounded-full text-xs font-semibold border cursor-pointer ${
              aba === id ? 'bg-ma-brand text-white border-ma-brand' : 'bg-[var(--bg)] border-[var(--line)]'
            }`}
          >
            {label}
          </button>
        ))}
        <a
          href="/apresentacao.html"
          target="_blank"
          rel="noreferrer"
          className="px-4 py-1.5 rounded-full text-xs font-semibold border border-[var(--line)] hover:border-ma-brand"
        >
          Como usar o painel (Apresentação) ↗
        </a>
      </div>

      {aba === 'escritorio' ? (
        <>
          <section className="ma-card space-y-4">
            <h2 className="font-serif-ma text-xl font-semibold">Organograma</h2>
            <div className="max-w-xl mx-auto text-center p-3.5 rounded-xl border-2 border-ma-brand">
              <div className="text-[11px] font-bold uppercase tracking-widest text-ma-brand">CEO</div>
              <div className="font-bold text-base">Dr. Maximiliano Ataíde</div>
              <div className="text-xs text-ma-muted mt-0.5">
                Direção e estratégia, comercial estratégico, acordos estratégicos, aprovação dos pagamentos e validação final.
              </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {COORDS.map((c) => (
                <div key={c.n} className="space-y-2">
                  <div className="p-3 rounded-xl bg-[#1a1a1a] text-white space-y-0.5">
                    <div className="font-bold text-sm">{c.n}</div>
                    <div className="text-xs font-semibold text-[#ff5a5f]">{c.p}</div>
                    <div className="text-xs text-neutral-300">{c.f}</div>
                  </div>
                  {c.set.map((s) => (
                    <div key={s.n} className="p-2.5 rounded-xl border border-[var(--line)] text-xs space-y-1">
                      <div className="font-bold text-ma-brand">{s.n}</div>
                      {s.p.map(([q, fn]) => (
                        <div key={q}>
                          <b>{q}</b> <span className="text-ma-muted">{fn}</span>
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </section>

          <section className="ma-card space-y-3">
            <h2 className="font-serif-ma text-xl font-semibold">
              Fluxograma geral: como o escritório gira <small className="font-sans text-xs text-ma-muted font-normal">12 etapas</small>
            </h2>
            <div className="fx">
              {FLUXO_GERAL.map(([t, q, o, a], i) => (
                <div key={t} className="fxp">
                  <span className="fxn">{i + 1}</span>
                  <b className="text-sm">{t}</b>
                  <span className="text-xs font-medium">{q}</span>
                  <span className="text-xs text-ma-muted">{o}</span>
                  {a && (
                    <span className="mt-1 inline-block px-2 py-0.5 rounded-full text-[11px] font-semibold bg-[var(--info-bg)] text-[var(--info)]">
                      Claude: {a}
                    </span>
                  )}
                </div>
              ))}
            </div>
          </section>
        </>
      ) : (
        <div className="space-y-4">
          <section className="ma-card space-y-2">
            <h2 className="font-serif-ma text-xl font-semibold">Uma venda, duas frentes</h2>
            <p className="text-sm">
              O Comercial fecha o caso com as duas frentes juntas: a previdenciária (benefício no INSS) e a trabalhista
              (reintegração e indenização). A previdenciária vem primeiro e sustenta a trabalhista.
            </p>
          </section>

          <section className="ma-card space-y-2">
            <h2 className="font-serif-ma text-xl font-semibold">Marcos do caso (da contratação à sentença)</h2>
            <div className="grid grid-cols-1 md:grid-cols-[170px_1fr] gap-y-2 gap-x-4 text-sm">
              {MARCOS_METODO.map(([k, v]) => (
                <div key={k} className="contents">
                  <span className="font-bold text-ma-brand">{k}</span>
                  <span>{v}</span>
                </div>
              ))}
            </div>
          </section>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <section className="ma-card space-y-2 text-sm">
              <h3 className="font-serif-ma text-lg font-semibold">Roteiro de audiência</h3>
              <ul className="list-disc pl-5 space-y-1">
                <li>Admissão: data, função, salário e jornada.</li>
                <li>O que fazia de nocivo: movimentos, pesos, elevação acima do ombro e da cabeça.</li>
                <li>Repetição: só perguntar quando for alta.</li>
                <li>A dor vem do trabalho · benefício e retorno ao mesmo setor.</li>
              </ul>
            </section>
            <section className="ma-card space-y-2 text-sm">
              <h3 className="font-serif-ma text-lg font-semibold">Trava do roteiro: a prova da culpa</h3>
              <ul className="list-disc pl-5 space-y-1">
                <li>À testemunha: o trabalhador se queixou de dor ao superior? A quem, pelo nome?</li>
                <li>Depois da queixa, a empresa mudou o trabalhador de setor?</li>
                <li>Queixa sem providência mostra a negligência da empresa.</li>
                <li>A pergunta só vai ao roteiro se for verdade confirmada na preparação.</li>
              </ul>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}