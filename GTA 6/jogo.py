import WConio2
import os
import sys
import re
import io
import contextlib
import importlib
import masmorra
import random
import time
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame

pygame.mixer.init()


os.system('')
os.system('chcp 65001 > nul')
sys.stdout.reconfigure(encoding='utf-8')



BORDA_H = '═'    # topo e base
BORDA_V = '║'    # lados
RESET = '\033[0m'
BRANCO = '\033[97m'
AMARELO = '\033[93m'
VERMELHO = '\033[31m'
CINZA = '\033[90m'

padrao = re.compile(r'\033\[[0-9;]*m')

def converter(linha):
    celulas = []
    estiloAtual = RESET
    pos = 0
    for m in padrao.finditer(linha):
        for ch in linha[pos:m.start()]:
            celulas.append((ch, estiloAtual))
        estiloAtual = m.group(0)
        pos = m.end()
    for ch in linha[pos:]:
        celulas.append((ch, estiloAtual))
    return celulas

def carregar(nomeModulo):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        importlib.import_module(nomeModulo)
    return [converter(l) for l in buffer.getvalue().splitlines()]

def textoComoArte(texto, cor, altura=3):
    arte = [[] for _ in range(altura)]
    arte[altura // 2] = [(ch, cor) for ch in texto]
    return arte

def carregarOuTexto(nomeModulo, texto):
    # usa a arte do arquivo (ex: menu/continuar.py); se ele ainda não existir, usa texto simples
    try:
        return carregar(nomeModulo)
    except ModuleNotFoundError:
        return textoComoArte(texto, BRANCO)

titulo = carregar('menu.titulo')
novoJogoArte = carregarOuTexto('menu.novojogo', 'NOVO JOGO')
continuarArte = carregarOuTexto('menu.continuar', 'CONTINUAR')
creditosArte = carregar('menu.creditos')  
sairArte = carregar('menu.sair')
feitoArte = carregar('menu.feito')
vulgosArte = carregar('menu.vulgos')
# cada nome ocupa 3 linhas: separa a arte em blocos de 3
blocoVulgos = [vulgosArte[i:i + 3] for i in range(0, len(vulgosArte), 3)]

VERMELHO_VIVO = '\033[91m'

# posição de cada opção do menu
NOVO_JOGO, CONTINUAR, CREDITOS, SAIR = 0, 1, 2, 3
opcoes = [novoJogoArte, continuarArte, creditosArte, sairArte]
alturaOpcao = 2
esp = alturaOpcao + 2         

larguraTitulo = max(len(l) for l in titulo)
larguraOpcoes = max(len(l) for arte in opcoes for l in arte)
larguraFeito = max(len(l) for l in feitoArte)

# --- matrizes ---
linhas = 50
colunas = larguraTitulo + 28
menu = [[' '] * colunas for _ in range(linhas)]
estilo = [[RESET] * colunas for _ in range(linhas)]

os.system(f'mode con: cols={colunas + 2} lines={linhas + 3}')

def colocar(linha, coluna, texto, cor):
    for c in range(len(texto)):
        menu[linha][coluna + c] = texto[c]  
        estilo[linha][coluna + c] = cor

def colocarArte(linha, coluna, arte, apagado=False):
    for k in range(len(arte)):
        for c in range(len(arte[k])):
            ch, est = arte[k][c]
            if apagado and ch != ' ':
                est = CINZA           
            menu[linha + k][coluna + c] = ch
            estilo[linha + k][coluna + c] = est

def moverSelecao(atual, passo, liberado):
    # anda para cima/baixo pulando o 'Continuar' enquanto ele estiver bloqueado
    novo = atual + passo
    while 0 <= novo < len(opcoes):
        if novo == CONTINUAR and not liberado:
            novo += passo
            continue
        return novo
    return atual
      
ALTURA_FOGO = 18
LARG_FOGO = colunas - 2
calor = [[0] * (LARG_FOGO + 1) for _ in range(ALTURA_FOGO + 1)]

PALETA = [
    (' ', RESET),
    ('░', VERMELHO),
    ('▒', VERMELHO),
    ('▓', VERMELHO_VIVO),
    ('█', VERMELHO),
    ('▒', AMARELO),
    ('▓', AMARELO),
    ('█', AMARELO),
]

def atualizarFogo():
    
    # faíscas na linha de baixo
    for _ in range(LARG_FOGO // 9):
        calor[ALTURA_FOGO - 1][random.randrange(LARG_FOGO)] = 65
    
    # propaga o calor
    for y in range(ALTURA_FOGO):
        for x in range(LARG_FOGO):
            calor[y][x] = (calor[y][x] + calor[y][x + 1]
                           + calor[y + 1][x] + calor[y + 1][x + 1]) // 4

def colocarFogoAnimado(linhaTopo):
    for y in range(ALTURA_FOGO + 1):
        for x in range(LARG_FOGO):
            c = calor[y][x]
            indice = min(c * len(PALETA) // 22, len(PALETA) - 1)
            ch, est = PALETA[indice]
            if ch != ' ':
                menu[linhaTopo + y][1 + x] = ch
                estilo[linhaTopo + y][1 + x] = est

primeiraLinha = 16  
colunaOpcoes = (colunas - larguraOpcoes) // 2
colunaTexto = colunas // 2 - 6                     
colunaTitulo = (colunas - larguraTitulo) // 2
linhaTitulo = 2

selecionado = 0
oprx = colunaOpcoes - 3
opr = '>'

tela = 'Menu'
redesenhar = True
os.system('cls')

while True:
    # 'Continuar' só fica disponível depois de concluir uma masmorra (e some se o personagem morrer)
    liberado = masmorra.podeContinuar()
    if selecionado == CONTINUAR and not liberado:
        selecionado = NOVO_JOGO

    if tela == 'Menu':
        atualizarFogo()
        redesenhar = True

    if redesenhar:
        for i in range(linhas):
            for j in range(colunas):
                menu[i][j] = ' '
                estilo[i][j] = RESET

        for i in range(linhas):
            for j in range(colunas):
                if i == 0 or i == linhas - 1:
                    menu[i][j] = BORDA_H
                    estilo[i][j] = VERMELHO
                elif j == 0 or j == colunas - 1:
                    menu[i][j] = BORDA_V
                    estilo[i][j] = VERMELHO
        # cantos (com o bloco cheio, ficam iguais ao resto)
        menu[0][0] = '╔'
        menu[0][colunas - 1] = '╗'
        menu[linhas - 1][0] = '╚'
        menu[linhas - 1][colunas - 1] = '╝'

       

        if tela == 'Menu':
            colocarArte(linhaTitulo, colunaTitulo, titulo)

            colocarFogoAnimado(linhas - 1 - ALTURA_FOGO)

            for k in range(len(opcoes)):
                bloqueada = (k == CONTINUAR and not liberado)
                colocarArte(primeiraLinha + k * esp, colunaOpcoes,
                            opcoes[k], apagado=(k != selecionado or bloqueada))
            colocar(primeiraLinha + selecionado * esp + 1, oprx, opr, AMARELO)

        else: 
            colocarArte(linhaTitulo, (colunas - larguraFeito) // 2, feitoArte)
            linha = linhaTitulo + len(feitoArte) + 2
            for bloco in blocoVulgos:
                larg = max(len(l) for l in bloco)
                colocarArte(linha, (colunas - larg) // 2, bloco)
                linha += len(bloco) + 1 
            voltar = ''
            colocar(linha + 1, (colunas - len(voltar)) // 2, voltar, BRANCO)

        saida = ''
        for i in range(linhas):
            atual = None
            for j in range(colunas):
                if estilo[i][j] != atual:
                    atual = estilo[i][j]
                    saida += atual
                saida += menu[i][j]
            saida += RESET + '\n'

        WConio2.gotoxy(0, 0)
        print(saida, end='')
        redesenhar = False

    if WConio2.kbhit():
        codigo, letra = WConio2.getch()

        if tela == 'Menu':
            if letra == 's':
                novo = moverSelecao(selecionado, 1, liberado)
                if novo != selecionado:
                    selecionado = novo
                    redesenhar = True
            elif letra == 'w':
                novo = moverSelecao(selecionado, -1, liberado)
                if novo != selecionado:
                    selecionado = novo
                    redesenhar = True
            elif letra == '\r':
                if selecionado == NOVO_JOGO:
                    masmorra.novoJogo(colunas, linhas)    # cria o personagem e entra na masmorra
                    os.system('cls')
                    redesenhar = True
                elif selecionado == CONTINUAR:
                    masmorra.continuar(colunas, linhas)   # nova masmorra, mais difícil
                    os.system('cls')
                    redesenhar = True
                elif selecionado == CREDITOS:
                    tela = 'Creditos'
                    redesenhar = True
                elif selecionado == SAIR:
                    break
        else:
            if letra == '\r':
                tela = 'Menu'
                redesenhar = True

    time.sleep(0.05)
os.system('cls')
print(RESET + 'Obrigado por ter Jogado! \nAté mais!')