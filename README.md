# qrdrop

Transferência de arquivos entre celular e computador pela rede local, diretamente no navegador do celular, sem instalar aplicativos.

Versão: 1.0.0

## Funcionalidades

- Envio de fotos, vídeos e documentos do celular para o computador.
- Envio de imagens e textos copiados para a área de transferência do celular.
- Download no celular de arquivos disponibilizados pelo computador.
- Acesso por QR code exibido no terminal.
- Endereço com código aleatório gerado a cada execução.

## Requisitos

- Python 3
- qrencode

```bash
sudo apt install qrencode
```

## Instalação

```bash
git clone https://github.com/cristianmattar/qrdrop.git
cd qrdrop
chmod +x qrdrop.py
mkdir -p ~/.local/bin
ln -sfn "$PWD/qrdrop.py" ~/.local/bin/qrdrop
```

Se o firewall estiver ativo, libere a porta:

```bash
sudo ufw allow 8765/tcp
```

## Uso

```bash
qrdrop
```

Para usar outra porta:

```bash
qrdrop 8766
```

Aponte a câmera do celular para o QR code exibido no terminal. A página permite:

- **Enviar arquivos para o PC:** seleciona arquivos da galeria ou do gerenciador de arquivos.
- **Colar:** toque e segure na caixa de texto e escolha Colar para enviar uma imagem ou um texto copiado.
- **Arquivos disponíveis no PC:** lista os arquivos da pasta compartilhada para download no celular.

Os arquivos ficam em `~/Downloads/Compartilhar`. Para encerrar, pressione Ctrl+C no terminal.
