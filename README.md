# StemReaper

Programa de desktop para Linux, Windows e Mac. Ele pega um áudio que você pode usar, separa os stems com o [Demucs](https://github.com/facebookresearch/demucs) e abre um projeto do Reaper com click, uma track por stem e o mix original mudo.

O mesmo código roda nos três sistemas. A janela usa o Tk, que já vem com o Python. O Reaper continua sendo o Reaper: este programa só gera o `MultiTracks.RPP`.

## O que entra e o que fica de fora

Dá para usar:

- gravação sua, ensaio ou guia que você produziu
- áudio em domínio público
- áudio em Creative Commons, ou com outra licença que permita separar e reutilizar
- um vídeo **público do YouTube marcado como Creative Commons**

O programa recusa, antes de baixar:

- clipe ou música com a licença padrão do YouTube
- link que não seja do YouTube
- playlist (entra no máximo o vídeo do link)

A confirmação de um arquivo local é uma declaração sua. O programa não tem como olhar um WAV e saber quem é o dono. No YouTube a trava é técnica: o yt-dlp só é chamado para baixar depois que os metadados dizem Creative Commons. A atribuição do autor fica em `FONTE.txt`.

Separar um fonograma comercial ou um clipe oficial, mesmo para ensaiar, continua exigindo licença do titular. Esse repositório não traz áudio de terceiros.

## O que o projeto do Reaper contém

A ordem segue o ensaio com 6 stems:

1. Click, no BPM que você escolher, em 4/4
2. Vocals
3. Guitar
4. Bass
5. Drums
6. Piano
7. Other
8. Mix original, mudo, para comparar

No modelo de 4 stems (`htdemucs`) não existem guitarra nem piano. Os caminhos dentro do `.rpp` são relativos, com barra normal, para a mesma pasta abrir no Linux, no Windows e no Mac.

```text
Meu_Ensaio/
  FONTE.txt
  MultiTracks.RPP
  audio/fonte.wav
  stems/htdemucs_6s/fonte/vocals.wav
  stems/htdemucs_6s/fonte/guitar.wav
  ...
```

## Instalar

É preciso Python 3.10 ou mais novo, ffmpeg e o Reaper. O Demucs baixa o modelo na primeira separação e usa bastante CPU ou GPU. Por isso ele não vem embutido num instalador de vários gigabytes: a janela é leve e o PyTorch fica no ambiente Python.

Linux (Fedora, Debian e derivados):

```bash
sudo dnf install python3 python3-tkinter ffmpeg
# Debian/Ubuntu: sudo apt install python3 python3-tk python3-venv ffmpeg
# Fedora Atomic (Silverblue, Kinoite, Bazzite), o Tk não vem no Python da base:
# rpm-ostree install python3-tkinter
# reinicie, e só então crie o ambiente abaixo

python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[separate]"
```

Windows, no PowerShell, com Python e ffmpeg já no PATH:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[separate]"
```

Mac:

```bash
brew install python ffmpeg
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[separate]"
```

Para abrir pela janela:

```bash
stemreaper
```

Atalhos prontos, depois que o comando `stemreaper` estiver no PATH:

- Linux: `packaging/stemreaper.desktop`
- Windows: `packaging/StemReaper.bat`
- Mac: `packaging/StemReaper.command`

## Linha de comando

```bash
stemreaper --arquivo ensaio.wav --saida ~/Projetos --bpm 100 --confirmo-direitos
stemreaper --youtube "https://www.youtube.com/watch?v=ID" --saida ~/Projetos --confirmo-direitos
```

`--modelo htdemucs` usa 4 stems. O padrão é `htdemucs_6s`.

## Testes

Os testes rodam num Dev Container, sem instalar pacote no Python do Bazzite. O Demucs não entra nessa imagem: a suíte não separa áudio de verdade.

No Cursor: Command Palette, **Dev Containers: Reopen in Container**. Se ele procurar o Docker e não achar, a máquina usa Podman. Defina `dev.containers.dockerPath` como `podman` nas configurações do Cursor e abra de novo.

Dentro do container:

```bash
python -m unittest discover -s tests -v
```

Na primeira abertura o container instala o StemReaper com `pip install -e .`, só dentro da imagem.
