# Roteiro de Pedro — Blocos 5 e 6

**Duração prevista:** 2 min 15 s  
**Gravação:** narração com a própria voz. Grave cada bloco em trechos curtos e confira o texto da tela antes de narrar.

## Preparação da tela

Na raiz do repositório, abra a saída de fases preparada com:

```powershell
$python = '..\.venv-video\Scripts\python.exe'
& $python -m src.cli examples/demo_ordenacao_matriz.uc --show-phases --run | Out-File -Encoding utf8 ..\demo_fases_pedro.txt
notepad ..\demo_fases_pedro.txt
```

Aumente a fonte. Use `Ctrl+F` para localizar os trechos pela expressão indicada. Grave primeiro o Bloco 5 e depois o Bloco 6. O terminal deve estar na raiz `TrabalhoCompiladores-revisao` caso use o ambiente de revisão.

## Bloco 5 — Cobertura das quatro fases

**Tempo final do vídeo:** 3:45–5:05. Mostre o arquivo de saída e avance entre os trechos sem rolar depressa.

### Tokens — cerca de 17 segundos

Busque `FASE 1`. Mostre `FOR` e `PLUS_ASSIGN` na linha 18, `CONTINUE` na linha 19 e `TIMES_ASSIGN` na linha 21.

**Fala:**

> “Na primeira fase, a análise léxica transforma o texto do programa em tokens. Aqui, o compilador reconhece o `for`, o `continue` e os operadores compostos, como `+=` e `*=`. Esses tokens permitem que o restante do compilador identifique cada construção da linguagem.”

### Derivações — cerca de 17 segundos

Busque `linha 18: stmt -> for`.

**Fala:**

> “Na segunda fase, o parser reconhece a estrutura sintática do programa. Esta derivação mostra que a inicialização, a condição e o passo fazem parte do cabeçalho do `for`, seguido pelo corpo. O registro também aponta a linha 18 do código-fonte.”

### Tabela de símbolos — cerca de 19 segundos

Busque `Escopo: for@L18` e mostre em seguida `for@L28`, `for@L30` e `for@L43`.

**Fala:**

> “Na terceira fase, vemos a tabela de símbolos. Cada laço declarado com variável própria cria um escopo identificado pela linha do `for`. A tabela registra a variável de controle, seu tipo, a largura em bytes e o deslocamento usado pelo código gerado. Isso permite que os laços internos tenham variáveis locais ao próprio cabeçalho.”

### Código MVP — cerca de 32 segundos

Busque `limpa bloco interno antes de continue`. Mostre o `DMEM 4` antes do salto `DSVS L2`. Depois, busque `temp <- endereço` e acompanhe as instruções `ARMZ`, `CRVI`, `CRCT 2`, `MULT` e `ARMI`.

**Fala:**

> “Na quarta fase, o compilador gera instruções MEPA. Quando executa `continue`, ele libera quatro bytes do bloco interno e salta para o passo do laço, antes de testar a condição novamente. Na atribuição `v[i] *= 2`, o endereço de `v[i]` é guardado temporariamente. O compilador lê o valor, multiplica por dois e grava o resultado pelo mesmo endereço, evitando calcular o índice duas vezes.”

## Bloco 6 — Decisão de projeto

**Tempo final do vídeo:** 5:05–6:00. Mostre o diagrama da seção 2 de `docs/arquitetura.md` ou o trecho de código indicado abaixo.

**Fala sugerida:**

> “Uma decisão importante foi como gerar o `for` em uma única passagem pelo programa. No código-fonte, o passo do laço aparece antes do corpo, embora só deva executar depois dele. A alternativa seria construir uma árvore sintática completa e gerar o código em uma segunda passagem, o que exigiria uma refatoração maior. A solução implementada mantém a passagem única e usa quatro rótulos: condição, passo, corpo e saída. O `continue` salta para o passo e depois retorna à condição. Já o `break` vai para a saída. Antes desses desvios, o compilador libera o espaço usado por blocos internos que foram abandonados. Uma limitação atual é que o cabeçalho declara uma variável escalar por vez.”

**Tela e gesto:** acompanhe no diagrama o fluxo condição → corpo → passo → condição. Aponte a saída do laço ao mencionar o `break`.

## Conferência depois de gravar

- [ ] A narração é sua voz e cada fase fica legível na tela.
- [ ] O Bloco 5 dura aproximadamente 1 min 20 s.
- [ ] O Bloco 6 dura aproximadamente 55 s.
- [ ] As falas descrevem as instruções visíveis e não encobrem o terminal.
- [ ] Envie os dois arquivos ao responsável pela montagem do vídeo.
