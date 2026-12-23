# Onde treinar (Saúde.ia)

Em Treinos › Treinar › **Onde treinar**, o app lista parques, pistas de corrida, ciclovias e academias ao ar livre perto da pessoa, com a distância em linha reta e o botão "Como chegar" (Google Maps).

## Dados
- Fonte: OpenStreetMap, licença ODbL 1.0, lido do conjunto público da Overture Maps Foundation. A atribuição aparece na tela.
- `tools/locais/locais.py` gera `data/locais.json`. O arquivo é derivado do OpenStreetMap e continua sob a ODbL.
- Entram: parques e praças com nome e pelo menos 1 hectare, parques naturais com nome, pistas de corrida ou atletismo, ciclovias com nome e pelo menos 1 km somado.
- Saem: locais marcados como privados, condomínios, clubes, escolas e o que fica a mais de 60 km de qualquer sede de município.
- Para atualizar: `pip install pyarrow` e `python3 tools/locais/locais.py` (cerca de 1 minuto). O script não troca o arquivo se a quantidade cair mais de 30%.

## Academias (ambiente fechado)
- Botão "Academias", separado de "Ao ar livre". A tela avisa que costumam ser pagas e oferece a busca no Google Maps.
- Fonte: Overture Maps Foundation, tema Places. Só entram registros CDLA Permissive 2.0 (Meta, Microsoft e outros) e CC0. Registros da Foursquare (Apache 2.0) ficam de fora.
- `python3 tools/locais/academias.py` gera `data/academias/`, em quadrados de 2 graus. O app lê só os que ficam em volta do ponto escolhido.
- Entram lugares do tipo academia com nota de confiança de pelo menos 0,75 e nome de academia. Nomes que parecem de pessoas, personal trainers, pilates, dança e lutas ficam de fora. Telefone e redes sociais não são copiados.
- A lista não é conferida no local: pode ter academias que fecharam ou mudaram.

## Privacidade
- A lista vai dentro do app. A busca e a distância são feitas no aparelho; nenhuma localização é enviada.
- A localização só é pedida no toque em "Usar minha localização" e não é guardada. A cidade escolhida fica guardada no aparelho.
- "Como chegar" abre o Google Maps só com o destino.

## Limites
- O mapa é feito por voluntários. Há poucas academias ao ar livre mapeadas; a tela oferece uma busca no Google Maps.
- Pistas sem indicação de acesso podem ser de escola ou clube. A tela avisa.
- O app não diz se um lugar é seguro. "O mapa informa iluminação" só aparece quando o OpenStreetMap traz esse dado.
