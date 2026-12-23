# Onde treinar (Saúde.ia)

Em Treinos › Treinar › **Onde treinar**, o app lista parques, pistas de corrida, ciclovias e academias ao ar livre perto da pessoa, com a distância em linha reta e o botão "Como chegar" (Google Maps).

## Dados
- Fonte: OpenStreetMap, licença ODbL 1.0, lido do conjunto público da Overture Maps Foundation. A atribuição aparece na tela.
- `tools/locais/locais.py` gera `data/locais.json`. O arquivo é derivado do OpenStreetMap e continua sob a ODbL.
- Entram: parques e praças com nome e pelo menos 1 hectare, parques naturais com nome, pistas de corrida ou atletismo, ciclovias com nome e pelo menos 1 km somado.
- Saem: locais marcados como privados, condomínios, clubes, escolas e o que fica a mais de 60 km de qualquer sede de município.
- Para atualizar: `pip install pyarrow` e `python3 tools/locais/locais.py` (cerca de 1 minuto). O script não troca o arquivo se a quantidade cair mais de 30%.

## Privacidade
- A lista vai dentro do app. A busca e a distância são feitas no aparelho; nenhuma localização é enviada.
- A localização só é pedida no toque em "Usar minha localização" e não é guardada. A cidade escolhida fica guardada no aparelho.
- "Como chegar" abre o Google Maps só com o destino.

## Limites
- O mapa é feito por voluntários. Há poucas academias ao ar livre mapeadas; a tela oferece uma busca no Google Maps.
- Pistas sem indicação de acesso podem ser de escola ou clube. A tela avisa.
- O app não diz se um lugar é seguro. "O mapa informa iluminação" só aparece quando o OpenStreetMap traz esse dado.
