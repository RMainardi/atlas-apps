# saúde.ia: peso e balança Bluetooth (beta.19, ampliado no beta.20)

## O que faz
- **Painel "Peso":** último peso, variação em 7 e 30 dias, IMC (se houver altura) e gráfico de 90 dias.
- **Registro à mão:** funciona no navegador e no app.
- **Balança Bluetooth:** lê o peso de balanças que transmitem as medidas por Bluetooth, como as do app OKOK/Chipsea (Quality House e similares).
  - Não precisa de login nem de internet.
  - Não usa o app do fabricante.

## Compatibilidade (beta.20)
| Família | Exemplos | Como o app lê | Dados |
|---|---|---|---|
| OKOK / Chipsea | Quality House e muitas marcas vendidas no Brasil | Anúncio Bluetooth; reconhecimento pelo peso do visor | Peso (+ dados brutos) |
| Xiaomi Mi Scale (v1) | XMTZC01HM / 04HM | Anúncio (serviço 0x181D), reconhecida sozinha | Peso, estabilidade, kg/lb/jin |
| Xiaomi Mi Body Composition (v2) | XMTZC02HM / 05HM | Anúncio (serviço 0x181B), reconhecida sozinha | Peso e impedância |
| Padrão Bluetooth de peso | Balanças que seguem o Weight Scale / Body Composition Service | Conexão (0x2A9D e 0x2A9C) | Peso, gordura %, músculo %, água, metabolismo, impedância |
| Outras que transmitem o peso | Várias genéricas | Reconhecimento pelo visor | Peso |
| Protocolos fechados que exigem comando | QN/Yolanda (Renpho, Arboleaf), 1byone, Eufy, Beurer, Omron | Ainda não; use "Explorar" e "Exportar captura" | — |

## Como funciona
1. **Configurar (uma vez):**
   - O app procura sinais Bluetooth próximos.
   - Você sobe na balança e digita o peso do visor.
   - O app procura esse número nos sinais, testando várias posições, ordens de bytes e escalas (÷10, ÷20, ÷100, ÷200 e ÷1000). Ele escolhe o campo que bate e que muda enquanto você sobe.
   - Ficam salvos só o endereço da balança e o formato.
2. **Pesar:**
   - Toque em ⚖ Pesar e suba na balança.
   - O peso aparece ao vivo. Quando fica igual por 1,5 s, é salvo sozinho e falado em voz.
   - Dá para desfazer.
3. **Dados brutos:** cada pesagem guarda os bytes enviados pela balança. Quando o campo de impedância for identificado, dará para estimar gordura, água e músculo, sempre como estimativa.

## Diagnóstico
- **Aparelhos encontrados:** mostra nome, endereço, sinal e quantas variações cada aparelho enviou. A balança é a que muda quando você sobe.
- **Explorar:** conecta à balança e lista serviços, leituras e notificações. Só lê e não grava nada na balança.
- **Exportar captura:** gera um texto com os sinais e as notificações para enviar ao suporte. Use se o reconhecimento falhar.

## Limites
- O app do fabricante (OKOK) precisa estar fechado: a balança costuma aceitar uma conexão por vez.
- Algumas balanças embaralham os bytes (por exemplo, com XOR). Nesse caso o reconhecimento automático falha, e a captura exportada permite criar o decodificador.
- Composição corporal ainda não é calculada.
- O formato da Quality House do usuário ainda não foi confirmado em aparelho.

## Android
- `Scale.java`: busca sem filtro, por até 90 s, repassando um anúncio só quando o conteúdo muda ou a cada 2 s. Também explora a conexão GATT, só com leitura e notificações.
- Pontes `scaleScan`, `scaleStop`, `scaleExplore` e `scaleDisconnect`.
- Usa as permissões de Bluetooth já pedidas para a cinta cardíaca.
