# Assinatura eletrônica no aparelho (beta.11)

Disponível em **gestão.ia**, **pessoal.ia** e **autônomo.ia**: menu ☰ › Assinar documento, ou ⋯ › Assinar documento em um registro.

## Como funciona
1. Quem assina digita o nome completo, desenha a rubrica e marca o aceite ("Declaro que li este documento e aceito assiná-lo eletronicamente neste aparelho").
2. O app monta o conteúdo em ordem fixa: documento, nome, aceite, data com fuso, chave pública do aparelho e SHA-256 da rubrica. Em seguida calcula o SHA-256 desse conteúdo e o lacra com uma chave **ECDSA P-256**. A parte privada da chave é gerada no aparelho e não sai dele (não exportável, guardada no IndexedDB).
3. Resultado:
   - termo para **PDF ou impressão**, com rubrica, tabela de registro e código;
   - **arquivo de conferência (.json)**;
   - lista em ☰ › Documentos assinados, guardada no cofre cifrado do app.
4. Para conferir: em `verificar.html` no site, ou no próprio app ("Conferir agora"). A conferência acontece no navegador e nada é enviado. O resultado aponta alteração no texto, no nome, na data, na rubrica ou no lacre.

## Valor jurídico (resumo, não é parecer)
- É uma assinatura eletrônica **simples** (MP 2.200-2/2001, art. 10, § 2º): vale quando as partes aceitam o método. O aceite explícito fica registrado em cada documento.
- Comprova a **integridade** do documento e o **aparelho** que o lacrou. Não comprova, por si só, a **identidade** de quem assinou.
- Quando a identidade importa, há o atalho "Assinar também no gov.br": assinatura **avançada**, gratuita, com conta prata ou ouro.

## Limites conhecidos
- Se os dados do app forem apagados ou o app for reinstalado, o aparelho passa a usar uma chave nova. As assinaturas antigas continuam conferíveis pelo .json, que carrega a chave pública.
- Não há carimbo de tempo de terceiros: a data vem do relógio do aparelho.
