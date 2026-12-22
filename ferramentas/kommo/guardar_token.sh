#!/bin/bash
# Guarda o token do Kommo no Keychain (serviço kommo-mataide, conta leitura) sem mostrar nada na tela.
echo ""
echo "1) Agora vá ao Kommo e clique em COPIAR no token de longa duração."
read -p "2) Depois volte aqui e aperte Enter... " _
T="$(pbpaste)"
P=$(echo -n "$T" | tr -cd '.' | wc -c | tr -d ' ')
if [ ${#T} -lt 300 ] || [ "$P" != "2" ]; then
  echo "O que está copiado não parece o token (tamanho ${#T}). Copie o token no Kommo e rode de novo."; exit 1
fi
security add-generic-password -s kommo-mataide -a leitura -U -w "$T" && echo "Token guardado. Pode avisar o Claude." 
