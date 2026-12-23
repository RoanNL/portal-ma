import { useEffect, useRef, useState } from 'react';

let fonte = null;
let estadoAtual = 'desconectado';
const ouvintesEvento = new Set();
const ouvintesEstado = new Set();

function atualizarEstado(novoEstado) {
  if (estadoAtual === novoEstado) return;
  estadoAtual = novoEstado;
  ouvintesEstado.forEach((fn) => fn(estadoAtual));
}

function garantirConexao() {
  if (fonte || typeof window === 'undefined' || typeof EventSource === 'undefined') {
    return;
  }
  atualizarEstado('conectando');
  const es = new EventSource('/api/eventos');
  fonte = es;

  es.addEventListener('conectado', () => {
    atualizarEstado('conectado');
  });

  es.addEventListener('atualizacao', (msg) => {
    atualizarEstado('conectado');
    try {
      const evento = JSON.parse(msg.data);
      ouvintesEvento.forEach((fn) => fn(evento));
    } catch {
      // ignora payload inválido
    }
  });

  es.onerror = () => {
    if (es.readyState === EventSource.CLOSED) {
      atualizarEstado('desconectado');
    } else {
      atualizarEstado('reconectando');
    }
  };
}

function encerrarSeSemOuvintes() {
  if (ouvintesEvento.size === 0 && ouvintesEstado.size === 0 && fonte) {
    fonte.close();
    fonte = null;
    estadoAtual = 'desconectado';
  }
}

/**
 * Conecta ao canal SSE `/api/eventos` usando uma única conexão compartilhada por aba.
 */
export function useRealtime(onEvento) {
  const [status, setStatus] = useState(estadoAtual);
  const [ultimoEvento, setUltimoEvento] = useState(null);
  const callbackRef = useRef(onEvento);

  useEffect(() => {
    callbackRef.current = onEvento;
  }, [onEvento]);

  useEffect(() => {
    const tratarEstado = (st) => setStatus(st);
    const tratarEvento = (ev) => {
      setUltimoEvento(ev);
      if (callbackRef.current) {
        callbackRef.current(ev);
      }
    };

    ouvintesEstado.add(tratarEstado);
    ouvintesEvento.add(tratarEvento);
    garantirConexao();
    setStatus(estadoAtual);

    return () => {
      ouvintesEstado.delete(tratarEstado);
      ouvintesEvento.delete(tratarEvento);
      encerrarSeSemOuvintes();
    };
  }, []);

  return { status, ultimoEvento };
}