# diegosaldiva.com — versão estática (sem Cargo)

Site em HTML/CSS puro, publicado de graça pelo GitHub Pages e editável pelo **Pages CMS**.

## Editar o site (painel)

1. Entre em **https://app.pagescms.org** com a sua conta do GitHub.
2. Na primeira vez, instale o app do Pages CMS na sua conta e escolha o repositório `site-diegosaldiva.com`.
3. No menu da esquerda:
   - **Páginas e projetos**: abra um projeto e, em **Galerias de fotos**, arraste as fotos para mudar a ordem,
     use **+** para adicionar e **×** para remover. Dá para mudar o tipo da galeria (livre, slideshow, grade…).
   - **Home (ordem dos projetos)**: muda a ordem dos projetos e das seções da home.
   - **Fotos**: todas as imagens do site; dá para enviar novas daqui também.
4. Clique em **Save**. O site se atualiza sozinho em 1–2 minutos (acompanhe em *Actions* no GitHub).

### Galerias livres
- **Posição: Original** — cada foto fica onde estava no Cargo; fotos novas entram embaixo, em layout automático.
- **Posição: Automático** — todas as fotos são arrumadas sozinhas, na ordem da lista.
- O visitante pode arrastar as fotos com o mouse (como no Cargo).

### Projeto novo
Em **Páginas e projetos → Novo projeto**: título, miniatura e uma galeria com fotos. Depois, em **Home**,
adicione o projeto a uma seção para ele aparecer na home. O endereço vem do título
(ex.: "Novo Projeto" → `/novo-projeto/`).

## Como funciona

- `content/pages/*.yml`: uma página por arquivo (texto, galerias, legendas).
- `content/home.yml`: seções e ordem dos projetos na home.
- `img/`: fotos. Fotos grandes são reduzidas para 2000px e as miniaturas são geradas na publicação.
- `_build/build.py`: gera o site em `_site/`. Roda no GitHub a cada mudança (`.github/workflows/deploy.yml`).
- `.pages.yml`: configuração do painel do Pages CMS.
- `style.css`, `site.js`, `fonts/`: visual, zoom, slideshows e fotos arrastáveis.

Para gerar localmente: `pip install pyyaml pillow && python3 _build/build.py` e abra `_site/`.

## Publicação
No GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.

## Ligar o domínio
O domínio diegosaldiva.com **não** foi comprado pelo Cargo (está na DreamHost), então continua seu.
Em **Settings → Pages → Custom domain**, coloque `diegosaldiva.com` e siga as instruções de DNS no painel da DreamHost
(mude só os registros do site, A/CNAME; **não mexa nos registros MX**, que são do e-mail).
Só cancele o Cargo depois que o site novo estiver no ar com o domínio.

## Diferenças em relação ao Cargo
- Formulário de contato → página /contact com e-mail, telefone, Instagram e formulário via [Web3Forms](https://web3forms.com)
  (aparece quando a *Access Key* está no campo "Formulário de contato" da página Contact, no painel).
- Fonte "ROM" (exclusiva do Cargo) → "Switzer" nos títulos (h1–h4), menu e legendas, e "Gambetta" no texto corrido (ambas gratuitas, do Fontshare; licença ITF Free Font License).
- Corrigido: o link do Instagram no menu do celular apontava para o perfil do Cargo.
- Pendências que já existiam no Cargo: texto "Lorem ipsum" na Tabula Musica e imagens provisórias
  (retângulos cinza) em Music Portraits.
