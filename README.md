# Gif Wallpaper

Define GIFs animados como wallpaper no Linux (**X11 / GNOME**), com uma interface para gerenciar a biblioteca.

## Requisitos
- Sessão X11 (em Wayland não funciona)
- GNOME Shell 3.36 (Ubuntu 20.04) para a extensão de camada — veja abaixo
- Python 3 e GTK3 do sistema:
  ```bash
  sudo apt install python3-venv python3-gi gir1.2-gtk-3.0
  ```

## Instalar
```bash
./install.sh              # instala no venv + atalho no menu e na Área de Trabalho
./install.sh --autostart  # idem, e reaplica o último wallpaper ao iniciar a sessão
```
Rode de novo para atualizar. O venv fica em `~/.local/share/gifwall/venv`.

### Extensão do GNOME Shell (camada do fundo)
O `install.sh` também instala a extensão `gifwall@local` (em `~/.local/share/gnome-shell/extensions/`) e a ativa, mantendo as extensões que você já tinha. Ela move a janela do GIF para a camada do fundo do GNOME, **acima do wallpaper original e abaixo dos ícones da Área de Trabalho**, e mostra uma cópia escurecida dele no fundo do Activities (o overview do GNOME tem um fundo próprio, só com a imagem). Sem ela, o GIF cobriria os ícones.

**Depois da primeira instalação, reinicie o shell uma vez**: `Alt+F2`, digite `r` e Enter (ou faça logout/login). Confira com:
```bash
gnome-extensions info gifwall@local   # State: ENABLED
```
Se aparecer `INITIALIZED`, ative com `gnome-extensions enable gifwall@local` e, se preciso, reinicie o shell de novo.

## Usar
Abra **Gif Wallpaper** pelo menu de aplicativos, pelo ícone na Área de Trabalho (se o GNOME pedir, clique direito → *Permitir execução*) ou pelo terminal: `gifwall`.

- **Adicionar…** ou arrastar GIFs para a janela: copia para a biblioteca
- Duplo clique numa miniatura (ou clique direito → *Definir como wallpaper*): aplica
- **Parar**: remove o wallpaper animado
- Clique direito → *Excluir*: apaga o GIF da biblioteca

### Exemplo: definir um GIF pelo terminal
```bash
# na raiz do projeto: guarde seus GIFs em ./data/gifs
mkdir -p ./data/gifs
GIF="$(realpath ./data/gifs/chuva.gif)"   # caminho absoluto: o player roda fora desta pasta

# aplica como wallpaper (roda em segundo plano, sobrevive ao fechar o terminal)
setsid gifwall-player "$GIF" >/dev/null 2>&1 &

# opcional: marca como ativo, para o --autostart reaplicar no próximo login
echo -n "$GIF" > ~/.local/share/gifwall/current.txt

# para parar
pkill -f gifwall.player
```

O wallpaper continua rodando mesmo depois de fechar a janela. Ao trocar de wallpaper, o novo player sobe por baixo do antigo e só então o antigo é encerrado, então não há intervalo sem GIF na tela.

## Onde ficam os dados
`~/.local/share/gifwall/`: `gifs/` (biblioteca) e `current.txt` (wallpaper ativo). Reinstalar não apaga nada.

## Desinstalar
```bash
pkill -f gifwall.player
gnome-extensions disable gifwall@local
rm -rf ~/.local/share/gnome-shell/extensions/gifwall@local ~/.local/share/gifwall/venv ~/.local/bin/gifwall* \
       ~/.local/share/applications/gifwall.desktop ~/.config/autostart/gifwall.desktop \
       ~/Desktop/gifwall.desktop
# para apagar também a biblioteca: rm -rf ~/.local/share/gifwall
```

## Desempenho
O player decodifica o GIF inteiro uma vez ao iniciar (1 a 3 s) e guarda os quadros na RAM. Em troca, gasta cerca de 0,5% de CPU depois disso. A RAM é aproximadamente o tamanho descomprimido do GIF (`largura × altura × 4 bytes × quadros`; ex.: 1596×892 com 25 quadros ≈ 200 MB). GIFs que passam de 600 MB descomprimidos caem num modo mais lento, que decodifica ao vivo. GIFs maiores que a tela são reduzidos para o tamanho dela.

## Limitações
Só monitor principal, só X11, só GNOME Shell 3.36, e GIFs muito pesados usam bastante RAM (veja Desempenho). Se o shell recriar o fundo (ex.: ao conectar um monitor), reaplique o wallpaper. A miniatura do workspace no Activities ainda mostra a imagem original.

## Demonstração
GIF usado como wallpaper:

![GIF do wallpaper](data/gif/gif-desktop-wallpaper.gif)

Wallpaper aplicado, com o aplicativo aberto:

![Wallpaper aplicado com o Gif Wallpaper aberto](data/images/Screenshot%20from%202027-01-01%2013-03-29.png)
