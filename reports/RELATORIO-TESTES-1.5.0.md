# Relatório de testes da versão 1.5.0

* Branch: `feature/1.5.0-musicas-curtidas` (junto com a 1.4.0)
* Pacote: `dist/SpotifyNVDA-1.5.0.nvda-addon`
* SHA-256: `de5534f17bc72aaa7c76b3200eac81bb03c22c36c672d8828e88dbf21a800373`
* Mudança: Músicas Curtidas em primeiro lugar nas playlists e na escolha do NVDA+Alt+L: abrir, tocar, ordenar na janela, buscar, adicionar e remover.
* Endpoints conferidos na documentação do Spotify: `GET /me/tracks` (`user-library-read`), `PUT` e `DELETE /me/library?uris=` (`user-library-modify`). `PUT /me/player/play` só documenta contextos de álbum, artista e playlist; por isso as músicas são enviadas em `uris`.
* Ambiente: Windows 11, NVDA 2025.3.3, Python 3.11 e 3.13, wxPython 4.4.0, MSAA (comtypes).

## Resultado final

**616 testes · 616 aprovados · 0 falhas**, gerado por `python build.py --release`.

| Suíte | Testes | Aprovados | Falharam |
|---|---|---|---|
| Unidades (Python 3.11) | 102 | 102 | 0 |
| Unidades (Python 3.13) | 102 | 102 | 0 |
| Interface | 161 | 161 | 0 |
| Acessibilidade (inglês, com MSAA) | 87 | 87 | 0 |
| Acessibilidade (português, com MSAA) | 87 | 87 | 0 |
| Tradução | 9 | 9 | 0 |
| Segurança (vulnerabilidades) | 60 | 60 | 0 |
| NVDA instalado | 6 | 6 | 0 |
| Pacote | 2 | 2 | 0 |

Novos nesta versão: 5 de unidade e 20 de interface (FUN-28 e FUN-29, e o episódio de podcast no FUN-27), 2 de acessibilidade por idioma (ACE-21) e 2 casos a mais no SEG-20. O SEG-13 passou a conferir onze escopos.

## Execuções completas desta versão

| Nº | Testes | Aprovados | Falhas | Observação |
|---|---|---|---|---|
| 14 | 616 | 616 | 0 | Primeira execução completa da 1.5.0 |
| 15 | 616 | 616 | 0 | `build.py --release` (portão da versão) |

Nenhum problema encontrado nas rodadas de cada suíte durante a construção, por isso não há `PROBLEMAS-1.5.0.md`.

## Roteiro manual

Quem contribuiu com esta versão confirmou que ela funciona com uma conta de verdade. O resultado de cada caso (MAN-27 a MAN-29 de [TESTES-MANUAIS.md](../docs/TESTES-MANUAIS.md)) não foi anotado separadamente.
