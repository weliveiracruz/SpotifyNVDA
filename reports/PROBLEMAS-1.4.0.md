# Problemas encontrados na versão 1.4.0

Encontrados durante a construção e os testes, antes de gerar a versão. Todos corrigidos; a versão só foi gerada com 0 falhas.

## Problemas do complemento (P)

Nenhum.

## Problemas dos testes (T)

| ID | Teste | Causa | Correção |
|---|---|---|---|
| T-16 | test_accessibility (inglês e português): ACE-01 na escolha da playlist | A comparação tirava o "&" do nome lido pelo MSAA como se fosse marca de letra de atalho; num artista com "&" de verdade ("Chitãozinho & Xororó") os nomes iguais pareciam diferentes | O nome do MSAA, que já vem sem a marca, é comparado como foi lido |
