# diegosaldiva.com — versão estática (sem Cargo)

Site em HTML/CSS puro, sem nenhuma mensalidade de plataforma. Hospedagem gratuita em:
- **Cloudflare Pages** (recomendado): arraste a pasta em dash.cloudflare.com → Workers & Pages → Create → Pages → Upload assets.
- ou **Netlify** (app.netlify.com/drop: arraste a pasta)
- ou **GitHub Pages**.

## Ligar o domínio
O domínio diegosaldiva.com **não** foi comprado pelo Cargo, então ele continua seu.
No painel da hospedagem, adicione "Custom domain" = diegosaldiva.com e siga as instruções de DNS
(no registrador onde você comprou o domínio). Só cancele o Cargo depois que o site novo estiver no ar.

## Estrutura
- `index.html`, `about/`, `gigantes/` … : páginas (mesmos endereços do site antigo)
- `img/` : fotos otimizadas (máx. 2000px); `img/thumb/` : miniaturas
- `style.css`, `site.js` : visual, zoom das fotos e slideshows
- `_build/` : script que gerou as páginas a partir do conteúdo exportado do Cargo (`content.json`)

## O que mudou
- Formulário de contato → página /contact com e-mail, telefone e Instagram (sem servidor necessário).
- Fonte "ROM" (exclusiva do Cargo) → "Switzer" (gratuita, do Fontshare, visual parecido; licença ITF Free Font License).
- Corrigido: o link do Instagram no menu do celular apontava para o perfil do Cargo.
