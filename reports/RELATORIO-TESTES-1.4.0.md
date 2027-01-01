# Relatório de testes da versão 1.4.0

* Branch: `feature/1.5.0-musicas-curtidas` (a 1.4.0 segue junto com a 1.5.0)
* Pacote: `dist/SpotifyNVDA-1.4.0.nvda-addon`
* SHA-256: `6b6edae416550f64b1109c77a7b0423d98385206bff51c122f75bb244201c999`
* Mudança: novo atalho NVDA+Alt+L, que adiciona a música que está tocando a uma das playlists do usuário, sem precisar da janela Spotify.
* Ambiente: Windows 11, NVDA 2025.3.3, Python 3.11 e 3.13, wxPython 4.4.0, MSAA (comtypes).

## Resultado final

**582 testes · 582 aprovados · 0 falhas**, gerado por `python build.py --release`.

| Suíte | Testes | Aprovados | Falharam |
|---|---|---|---|
| Unidades (Python 3.11) | 97 | 97 | 0 |
| Unidades (Python 3.13) | 97 | 97 | 0 |
| Interface | 141 | 141 | 0 |
| Acessibilidade (inglês, com MSAA) | 85 | 85 | 0 |
| Acessibilidade (português, com MSAA) | 85 | 85 | 0 |
| Tradução | 9 | 9 | 0 |
| Segurança (vulnerabilidades) | 60 | 60 | 0 |
| NVDA instalado | 6 | 6 | 0 |
| Pacote | 2 | 2 | 0 |

Novos nesta versão: 2 de unidade e 12 de interface (FUN-27), 6 de acessibilidade por idioma (ACE-20 e a janela de escolha da playlist em ACE-01, ACE-02 e ACE-08) e 1 de segurança (SEG-08).

## Execuções completas desta versão

| Nº | Testes | Aprovados | Falhas | Observação |
|---|---|---|---|---|
| 12 | 582 | 582 | 0 | Primeira execução completa da 1.4.0 |
| 13 | 582 | 582 | 0 | `build.py --release` (portão da versão) |

A falha da rodada de cada suíte durante a construção está em [PROBLEMAS-1.4.0.md](PROBLEMAS-1.4.0.md): nenhuma do complemento e 1 dos testes.

## Roteiro manual

O NVDA+Alt+L segue na 1.5.0; veja o [relatório da 1.5.0](RELATORIO-TESTES-1.5.0.md).
