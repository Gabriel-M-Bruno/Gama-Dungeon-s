import WConio2
import random
import time
import os
import sys
from PIL import Image, ImageDraw
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame
import math


PASTA = os.path.dirname(os.path.abspath(__file__))


def tocarMusica(arquivo='musica.mp3', volume=1):
    """Começa a música do combate em loop."""
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(os.path.join(PASTA, 'soundtrack', arquivo))
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play(-1)
    except pygame.error:
        pass   # sem áudio disponível: o combate segue sem música


def pararMusica():
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()

def paraBraille(img, limite=30):
    """Converte uma imagem 'L' (altura múltipla de 4) em linhas de braille."""
    pw, ph = img.size
    px = img.load()
    pontos = ((0, 0, 0x01), (0, 1, 0x02), (0, 2, 0x04), (1, 0, 0x08),
              (1, 1, 0x10), (1, 2, 0x20), (0, 3, 0x40), (1, 3, 0x80))
    linhas = []
    for y in range(0, ph, 4):
        l = ''
        for x in range(0, pw, 2):
            bits = 0
            for dx, dy, b in pontos:
                if px[x + dx, y + dy] > limite:
                    bits |= b
            l += chr(0x2800 + bits) if bits else ' '
        linhas.append(l)
    return linhas


def carregarFrames(nomeArquivo, largura=20, limite=30, corte=0.75, mov=2):
    """Devolve uma lista de quadros (cada um é uma lista de linhas braille).
    corte: ponto da altura (0 a 1) onde o corpo 'divide'. Acima dele, respira;
           abaixo (pernas), fica parado. Use 1.0 para o sprite todo 'respirar'
           (bom para slime).
    mov:   quantos pontos a parte de cima desce na expiração (4 pontos = 1 linha)."""
    img = Image.open(os.path.join(PASTA, nomeArquivo)).convert('L')
    caixa = img.point(lambda v: 255 if v > 60 else 0).getbbox()
    img = img.crop(caixa)

    pw = largura * 2
    ph = round(img.height * pw / img.width)
    ph += (-ph) % 4
    img = img.resize((pw, ph), Image.BOX)

    y = max(mov + 2, min(ph, round(ph * corte)))   # linha de corte

    quadros = []
    for d in range(mov + 1):                       # d = quanto desceu (0..mov)
        f = Image.new('L', (pw, ph), 0)
        if y < ph:
            f.paste(img.crop((0, y, pw, ph)), (0, y))          # pernas fixas
        topo = img.crop((0, 0, pw, y)).resize((pw, y - d), Image.BOX)
        f.paste(topo, (0, d))                                   # tronco desce d pontos
        quadros.append(paraBraille(f, limite))

    # vai e volta: 0,1,2,1,0,1,2,1...
    return quadros + quadros[-2:0:-1]

def carregarFramesOuPadrao(nomeArquivo, padrao, **opcoes):
    """Se o sprite ainda não existe (está sendo feito), usa o sprite padrão."""
    if os.path.exists(os.path.join(PASTA, nomeArquivo)):
        return carregarFrames(nomeArquivo, **opcoes)
    return padrao

def carregarImpacto(nomeArquivo, larguras=(5, 9, 13), limite=30):
    """Devolve a explosão em vários tamanhos (pequeno -> grande)."""
    img = Image.open(os.path.join(PASTA, nomeArquivo)).convert('L')
    caixa = img.point(lambda v: 255 if v > 60 else 0).getbbox()
    img = img.crop(caixa)

    quadros = []
    for largura in larguras:
        pw = largura * 2
        ph = round(img.height * pw / img.width)
        ph += (-ph) % 4
        quadros.append(paraBraille(img.resize((pw, ph), Image.BOX), limite))
    return quadros

IMPACTO = carregarImpacto('sprite/impacto.png')

def quadroSpeedLines(linhas, colunas, densidade=0.6):
    """Linhas verticais estilo anime, do tamanho de um sprite.
    densidade: fração das colunas de pontos que recebem uma linha (0 a 1).
    Sorteadas a cada chamada, então as linhas tremem de quadro para quadro."""
    pw, ph = colunas * 2, linhas * 4
    f = Image.new('L', (pw, ph), 0)
    d = ImageDraw.Draw(f)
    for x in random.sample(range(pw), int(pw * densidade)):
        tam = random.randint(int(ph * 0.4), ph)      # comprimento da linha
        y0 = random.randint(0, ph - tam)             # onde ela começa
        d.line((x, y0, x, y0 + tam), fill=255)
    return paraBraille(f)

PROJETEIS = {
    'Arqueiro': ('flecha', 0.5),
    'Mago':     ('bola',   0.6),
}

def animar(tipo, quem, dur=0.5, atraso=0, **extra):
    """Liga uma animação ('teleporte', 'impacto', 'flecha' ou 'bola') em 'jogador' ou 'inimigo'.
    atraso: segundos de espera antes de a animação começar.
    extra: dados a mais da animação (ex.: acertou=True)."""
    inicio = time.time() + atraso
    anim = {'tipo': tipo, 'quem': quem, 'inicio': inicio, 'dur': dur}
    anim.update(extra)
    estado['anims'].append(anim)
    estado['travaAte'] = max(estado['travaAte'], inicio + dur)


def efeitoAtaque(quem, acertou):
    """Atacante vira raios e, se acertou, o alvo recebe o impacto, ao mesmo tempo.
    Classes com projétil (Arqueiro, Mago) lançam o projétil, e o impacto só
    começa quando ele chega."""
    alvo = 'inimigo' if quem == 'jogador' else 'jogador'
    projetil = PROJETEIS.get(jogador.get('classe')) if quem == 'jogador' else None
    if projetil:
        tipo, voo = projetil
        animar(tipo, 'jogador', voo, acertou=acertou)
        if acertou:
            animar('impacto', alvo, atraso=voo)
        return
    animar('teleporte', quem)
    if acertou:
        animar('impacto', alvo)

# --- cores (códigos ANSI) ---
RESET = '\033[0m'
BRANCO = '\033[97m'
AMARELO = '\033[93m'
VERMELHO = '\033[31m'
VERDE = '\033[92m'
CINZA = '\033[90m'
CIANO = '\033[96m'

# moldura externa (igual à do jogo.py)
BORDA_H = '═'
BORDA_V = '║'

SPRITE_JOGADOR = carregarFrames('sprite/cavaleiro.png', largura=20)
SPRITE_JOGADOR_ESPADA = carregarFrames('sprite/cavaleiroespada.png', largura=20)
SPRITE_JOGADOR_SO_ESCUDO = carregarFrames('sprite/cavaleirosoescudo.png', largura=20)
SPRITE_JOGADOR_ESCUDO = carregarFrames('sprite/cavaleiroescudo.png', largura=20)
SPRITE_MAGO = carregarFrames('sprite/mago.png', largura=20)
SPRITE_MAGO_ORBE = carregarFramesOuPadrao('sprite/magoorbe.png', SPRITE_MAGO, largura=20)
SPRITE_MAGO_CAJADO = carregarFramesOuPadrao('sprite/magocajado.png', SPRITE_MAGO, largura=20)
SPRITE_MAGO_DOUBLE = carregarFramesOuPadrao('sprite/magodouble.png', SPRITE_MAGO_CAJADO, largura=20)
SPRITE_ARQUEIRO = carregarFrames('sprite/arqueiro.png', largura=20)
SPRITE_ARQUEIRO_ARCO = carregarFramesOuPadrao('sprite/arqueiroarco.png', SPRITE_ARQUEIRO, largura=20)
SPRITE_ARQUEIRO_OMBREIRA = carregarFramesOuPadrao('sprite/arqueiroombreira.png', SPRITE_ARQUEIRO, largura=20)
SPRITE_ARQUEIRO_DOUBLE = carregarFramesOuPadrao('sprite/arqueirodouble.png', SPRITE_ARQUEIRO_ARCO, largura=20)


# --- FUTURO SPRITESHEET DAS CLASSES ---
# Coloque o arquivo em: sprite/sprites.png
# Quando ele estiver pronto, configure aqui os retângulos (x, y, largura, altura)
# de cada classe e converta cada recorte com carregarFrames/paraBraille.
ARQUIVO_SPRITES_CLASSES = os.path.join(PASTA, 'sprite', 'sprites.png')
RECORTES_SPRITES_CLASSES = {
    'Mago': None,
    'Cavaleiro': None,
    'Arqueiro': None,
}


def obterSpriteParado(classe):
    """Retorna um quadro estatico do sprite da classe, sem respiracao."""
    sprites = {
        'Mago': SPRITE_MAGO,
        'Cavaleiro': SPRITE_JOGADOR,
        'Arqueiro': SPRITE_ARQUEIRO,
    }
    frames = sprites.get(classe, SPRITE_JOGADOR)
    return frames[0] if frames else []

TEMPO_FRAME = 0.25   # segundos por quadro (maior = respiração mais lenta)

# --- golpes do jogador (mexa aqui para balancear) ---
# golpe = (nome, dano minimo, dano maximo, precisao em %)
# o bonus de ataque do jogador (espadas) é somado ao dano
GOLPES = [
    ('Ataque',       4,  8, 100),
    ('Golpe Forte',  9, 15,  60),
    ('Chute Rapido', 3,  5,  95),
]
# A primeira opção mostra o rótulo da classe (MAGIAS, GOLPES ou ARCO).
OPCOES_FIXAS = ['CURAR', 'DEFENDER', 'FUGIR']   # grade 2x2

# preenchidos por iniciar():
#   jogador = {'nome', 'hp', 'hpMax', 'pocoes', 'ataque', 'defesa'}
#   inimigo = {'nome', 'hp', 'hpMax', 'danoMin', 'danoMax', 'sprite', 'cor', 'boss'(opcional)}
jogador = {}
inimigo = {}
estado = {}


def novoCombate():
    estado.clear()
    estado.update({
        'fase': 'acao',        # acao / golpes / mensagem
        'sel': 0,              # opção selecionada no menu principal
        'selGolpe': 0,         # opção selecionada na lista de golpes
        'fila': [],            # mensagens pendentes: (texto, efeito)
        'msg': 'O que o Heroi vai fazer?',
        'defendendo': False,
        'resultado': None,     # 'venceu' / 'perdeu' / 'fugiu'
        'anims': [],           # animações ativas
        'travaAte': 0,         # o Enter fica travado até esse horário
    })


# --- efeitos (rodam quando a mensagem aparece, como no Pokemon) ---
def tirarVida(alvo, dano):
    alvo['hp'] = max(0, alvo['hp'] - dano)

def curar(alvo, valor):
    alvo['hp'] = min(alvo['hpMax'], alvo['hp'] + valor)
    alvo['pocoes'] -= 1

def definirDefesa(valor):
    estado['defendendo'] = valor

def terminar(resultado):
    estado['resultado'] = resultado


def enfileirar(texto, efeito=None):
    estado['fila'].append((texto, efeito))


def turnoInimigo(hpJogador):
    acertou = random.randint(1, 100) <= 90
    enfileirar(f'{inimigo["nome"]} atacou!', lambda a=acertou: efeitoAtaque('inimigo', a))
    if acertou:
        dano = random.randint(inimigo['danoMin'], inimigo['danoMax'])
        dano = max(1, dano - jogador['defesa'])
        if estado['defendendo']:
            dano = max(1, dano // 2)
        enfileirar(f'Causou {dano} de dano!', lambda d=dano: tirarVida(jogador, d))
        hpJogador -= dano
    else:
        enfileirar('Mas errou!')
    enfileirar('', lambda: definirDefesa(False))
    if hpJogador <= 0:
        enfileirar('Heroi foi derrotado...', lambda: terminar('perdeu'))


def turnoJogador(acao, golpe=None):
    estado['fila'].clear()
    hpInimigo = inimigo['hp']
    hpJogador = jogador['hp']                      # NOVO: vida prevista do jogador no fim do turno

    if acao == 'golpe':
        nome, minimo, maximo, precisao = golpe
        acertou = random.randint(1, 100) <= precisao
        enfileirar(f'{jogador["nome"]} usou {nome}!', lambda a=acertou: efeitoAtaque('jogador', a))
        if acertou:
            dano = random.randint(minimo, maximo) + jogador['ataque']
            enfileirar(f'Causou {dano} de dano!', lambda d=dano: tirarVida(inimigo, d))
            hpInimigo -= dano
        else:
            enfileirar('Mas errou!')

    elif acao == 'curar':
        valor = 15
        enfileirar(f'{jogador["nome"]} usou uma pocao!', lambda v=valor: curar(jogador, v))
        enfileirar(f'Recuperou ate {valor} de vida!')
        hpJogador = min(jogador['hpMax'], hpJogador + valor)   # NOVO: já conta a cura

    elif acao == 'defender':
        enfileirar(f'{jogador["nome"]} se preparou para o ataque!', lambda: definirDefesa(True))

    elif acao == 'fugir':
        if random.randint(1, 100) <= 60:
            enfileirar(f'{jogador["nome"]} fugiu em seguranca!', lambda: terminar('fugiu'))
            return
        enfileirar('Nao conseguiu fugir!')

    if hpInimigo <= 0:
        enfileirar(f'{inimigo["nome"]} foi derrotado!', lambda: terminar('venceu'))
        return

    turnoInimigo(hpJogador)                        # NOVO: era turnoInimigo(jogador['hp'])

def proximaMensagem():
    """Mostra a próxima mensagem da fila. Quando acabar, volta ao menu."""
    while estado['fila']:
        texto, efeito = estado['fila'].pop(0)
        if efeito:
            efeito()
        if texto:
            estado['msg'] = texto
            return
    if estado['resultado']:
        return
    estado['msg'] = 'O que ' + jogador.get('nome', 'Heroi') + ' vai fazer?'
    estado['fase'] = 'acao'


def iniciar(colunas, linhas, heroi, monstro):
    """Roda o combate. Retorna 'venceu', 'perdeu' ou 'fugiu'.
    O dicionário do herói é alterado direto (vida, poções), então vale para a masmorra toda.

    `colunas` e `linhas` devem ser os mesmos valores usados no jogo.py
    (a janela é colunas+2 x linhas+3, então sobra margem)."""
    global jogador, inimigo
    jogador = heroi
    inimigo = monstro

    novoCombate()

    # --- matrizes estáticas (linhas x colunas), uma célula = um caractere ---
    matriz = [[' '] * colunas for _ in range(linhas)]
    estilo = [[RESET] * colunas for _ in range(linhas)]

    def colocar(linha, coluna, texto, cor=BRANCO):
        """Escreve texto/sprite SÓ no interior: 0 < linha < linhas-1 e 0 < coluna < colunas-1.
        Qualquer caractere fora desse intervalo é descartado, então a moldura
        nunca é sobrescrita nem empurrada."""
        if not (0 < linha < linhas - 1):
            return
        for c in range(len(texto)):
            j = coluna + c
            if 0 < j < colunas - 1:
                matriz[linha][j] = texto[c]
                estilo[linha][j] = cor

    def caixa(linha, coluna, altura, largura, cor=BRANCO):
        for j in range(1, largura - 1):
            colocar(linha, coluna + j, '─', cor)
            colocar(linha + altura - 1, coluna + j, '─', cor)
        for i in range(1, altura - 1):
            colocar(linha + i, coluna, '│', cor)
            colocar(linha + i, coluna + largura - 1, '│', cor)
        colocar(linha, coluna, '┌', cor)
        colocar(linha, coluna + largura - 1, '┐', cor)
        colocar(linha + altura - 1, coluna, '└', cor)
        colocar(linha + altura - 1, coluna + largura - 1, '┘', cor)

    def barra(linha, coluna, personagem):
        tam = 20
        proporcao = personagem['hp'] / personagem['hpMax']
        cheio = round(tam * proporcao)
        cor = VERDE if proporcao > 0.5 else (AMARELO if proporcao > 0.2 else VERMELHO)
        colocar(linha, coluna, '[', BRANCO)
        colocar(linha, coluna + 1, '█' * cheio, cor)
        colocar(linha, coluna + 1 + cheio, '░' * (tam - cheio), CINZA)
        colocar(linha, coluna + tam + 1, ']', BRANCO)
        colocar(linha + 1, coluna, f'HP {personagem["hp"]}/{personagem["hpMax"]}', BRANCO)
    
    def animAtiva(tipo, quem):
        agora = time.time()
        for a in estado['anims']:
            if a['tipo'] == tipo and a['quem'] == quem and 0 <= agora - a['inicio'] < a['dur']:
                return a
        return None

    def sobrepor(linha, coluna, texto, cor):
        """Como colocar, mas ignora espaços, para não apagar o sprite atrás."""
        for c, ch in enumerate(texto):
            if ch != ' ':
                colocar(linha, coluna + c, ch, cor)

    def desenharImpacto(a, linhaCentro, colunaCentro):
        progresso = (time.time() - a['inicio']) / a['dur']
        # duas explosões em posições diferentes e tamanhos defasados
        for (dl, dc), atraso in (((-3, -5), 0), ((2, 4), 1)):
            idx = min(int(progresso * len(IMPACTO)) + atraso, len(IMPACTO) - 1)
            imp = IMPACTO[idx]
            w = max(len(l) for l in imp)
            for k, l in enumerate(imp):
                sobrepor(linhaCentro + dl - len(imp) // 2 + k,
                         colunaCentro + dc - w // 2 + random.randint(-1, 1),
                         l, BRANCO)

    def desenharFlecha(progresso, origem, destino, cor=AMARELO):
        """Flecha em braille voando em linha reta de origem até destino, ambos (linha, coluna).
        progresso vai de 0 (saindo do arco) a 1 (ponta chegou no destino)."""
        progresso = max(0.0, min(1.0, progresso))
        # trabalha em pontos de braille: 1 coluna = 2 pontos, 1 linha = 4 pontos
        x0, y0 = origem[1] * 2, origem[0] * 4
        x1, y1 = destino[1] * 2, destino[0] * 4
        dist = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / dist, (y1 - y0) / dist      # direção do voo
        comprimento = 44                                  # tamanho da flecha em pontos
        dPonta = progresso * dist
        dCauda = max(0, dPonta - comprimento)             # no início a flecha "cresce" saindo do arco
        ponta = (x0 + ux * dPonta, y0 + uy * dPonta)
        cauda = (x0 + ux * dCauda, y0 + uy * dCauda)

        ang0 = math.atan2(uy, ux) + math.pi               # direção "para trás"
        tracos = [(cauda, ponta)]                         # haste
        for sinal in (1, -1):                             # ponta: dois traços abertos para trás
            a = ang0 + sinal * math.radians(25)
            tracos.append((ponta, (ponta[0] + 11 * math.cos(a), ponta[1] + 11 * math.sin(a))))
        if dPonta >= comprimento:                         # penas, só com a flecha inteira no ar
            base = (cauda[0] + ux * 10, cauda[1] + uy * 10)
            for sinal in (1, -1):
                a = ang0 + sinal * math.radians(28)
                tracos.append((base, (base[0] + 8 * math.cos(a), base[1] + 8 * math.sin(a))))

        # desenha numa imagem pequena (só a área da flecha) e converte para braille
        pts = [p for t in tracos for p in t]
        xmin = int(min(p[0] for p in pts)) - 2
        ymin = int(min(p[1] for p in pts)) - 2
        xmax = int(max(p[0] for p in pts)) + 2
        ymax = int(max(p[1] for p in pts)) + 2
        col0, lin0 = xmin // 2, ymin // 4                 # canto da imagem, alinhado às células
        pw = (xmax // 2 - col0 + 1) * 2
        ph = (ymax // 4 - lin0 + 1) * 4
        img = Image.new('L', (pw, ph), 0)
        d = ImageDraw.Draw(img)
        for (xa, ya), (xb, yb) in tracos:
            d.line((xa - col0 * 2, ya - lin0 * 4, xb - col0 * 2, yb - lin0 * 4), fill=255)
        for k, l in enumerate(paraBraille(img)):
            sobrepor(lin0 + k, col0, l, cor)

    def pintarCirculos(circulos, cor):
        """Desenha círculos (x, y, raio), em pontos de braille, e cola na tela com a cor dada."""
        if not circulos:
            return
        xmin = int(min(x - r for x, y, r in circulos)) - 2
        ymin = int(min(y - r for x, y, r in circulos)) - 2
        xmax = int(max(x + r for x, y, r in circulos)) + 2
        ymax = int(max(y + r for x, y, r in circulos)) + 2
        col0, lin0 = xmin // 2, ymin // 4
        pw = (xmax // 2 - col0 + 1) * 2
        ph = (ymax // 4 - lin0 + 1) * 4
        img = Image.new('L', (pw, ph), 0)
        d = ImageDraw.Draw(img)
        for x, y, r in circulos:
            x -= col0 * 2
            y -= lin0 * 4
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        for k, l in enumerate(paraBraille(img)):
            sobrepor(lin0 + k, col0, l, cor)

    def desenharBolaFogo(progresso, origem, destino):
        """Bola de fogo voando em linha reta de origem até destino, ambos (linha, coluna).
        progresso vai de 0 (saindo da mão) a 1 (chegou no destino)."""
        progresso = max(0.0, min(1.0, progresso))
        x0, y0 = origem[1] * 2, origem[0] * 4
        x1, y1 = destino[1] * 2, destino[0] * 4
        dist = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / dist, (y1 - y0) / dist      # direção do voo
        px, py = -uy, ux                                  # perpendicular (para a cauda balançar)
        dBola = progresso * dist
        cx, cy = x0 + ux * dBola, y0 + uy * dBola         # centro da bola
        raio = 5 + random.choice((-1, 0, 0, 1))           # o núcleo pulsa a cada quadro

        # cauda: círculos cada vez menores, balançando de lado a cada quadro
        cauda = []
        for i in range(1, 7):
            recuo = i * 5
            if recuo > dBola:                             # no início ainda não tem cauda
                break
            balanco = random.uniform(-3, 3) * (0.3 + i / 6)
            cauda.append((cx - ux * recuo + px * balanco,
                          cy - uy * recuo + py * balanco,
                          max(1.0, raio - i * 0.8)))
        pintarCirculos(cauda, VERMELHO)                   # cauda
        pintarCirculos([(cx, cy, raio)], AMARELO)         # núcleo
        pintarCirculos([(cx, cy, raio / 2)], BRANCO)      # centro quente
    def moldura():
        """Moldura fixa, desenhada direto na matriz (fora do alcance de colocar)."""
        for i in range(linhas):
            for j in range(colunas):
                if i == 0 or i == linhas - 1:
                    matriz[i][j] = BORDA_H
                    estilo[i][j] = VERMELHO
                elif j == 0 or j == colunas - 1:
                    matriz[i][j] = BORDA_V
                    estilo[i][j] = VERMELHO
        matriz[0][0] = '╔'
        matriz[0][colunas - 1] = '╗'
        matriz[linhas - 1][0] = '╚'
        matriz[linhas - 1][colunas - 1] = '╝'

    def desenhar():
        # limpa a matriz (não o terminal) e redesenha a moldura
        for i in range(linhas):
            for j in range(colunas):
                matriz[i][j] = ' '
                estilo[i][j] = RESET
        moldura()

        centro = colunas // 2

        # inimigo: sprite um pouco à direita do centro, caixa de status à esquerda dele
        frames = inimigo['sprite']
        spriteInimigo = frames[quadroAnim % len(frames)]
        larguraSprite = max(len(l) for l in spriteInimigo)
        corInimigo = inimigo['cor']
        if animAtiva('teleporte', 'inimigo'):
            spriteInimigo = quadroSpeedLines(len(spriteInimigo), larguraSprite)
            corInimigo = BRANCO
        colInimigo = centro + 26 - larguraSprite // 2
        caixa(4, colInimigo - 30, 5, 26)
        colocar(5, colInimigo - 28, inimigo['nome'], BRANCO)
        barra(6, colInimigo - 28, inimigo)
        for k in range(len(spriteInimigo)):
            colocar(6 + k, colInimigo, spriteInimigo[k], corInimigo)
        a = animAtiva('impacto', 'inimigo')
        if a:
            desenharImpacto(a, 6 + len(spriteInimigo) // 2, colInimigo + larguraSprite // 2)

        # jogador: sprite à esquerda, info à direita
        topo = linhas - 12
        # PREPARACAO PARA SPRITES DAS CLASSES:
        # Quando adicionar sprites.png, configure os recortes/frames abaixo.
        # Por enquanto, cada classe usa o sprite atual de cavaleiro como reserva.
        temEscudo = jogador.get('escudo')
        temEspada = jogador.get('ataque', 0) > 0
        if temEscudo and temEspada:
            spriteCavaleiro = SPRITE_JOGADOR_ESCUDO        # escudo + espada
        elif temEscudo:
            spriteCavaleiro = SPRITE_JOGADOR_SO_ESCUDO     # só o escudo
        elif temEspada:
            spriteCavaleiro = SPRITE_JOGADOR_ESPADA        # só a espada
        else:
            spriteCavaleiro = SPRITE_JOGADOR               # sem nada
                if jogador.get('orbe') and jogador.get('cajado'):
            spriteMago = SPRITE_MAGO_DOUBLE
        elif jogador.get('cajado'):
            spriteMago = SPRITE_MAGO_CAJADO
        elif jogador.get('orbe'):
            spriteMago = SPRITE_MAGO_ORBE
        else:
            spriteMago = SPRITE_MAGO
        if jogador.get('arco') and jogador.get('escudo'):
            spriteArqueiro = SPRITE_ARQUEIRO_DOUBLE
        elif jogador.get('escudo'):
            spriteArqueiro = SPRITE_ARQUEIRO_OMBREIRA
        elif jogador.get('arco'):
            spriteArqueiro = SPRITE_ARQUEIRO_ARCO
        else:
            spriteArqueiro = SPRITE_ARQUEIRO
        SPRITES_CLASSES = {
            'Mago': spriteMago,
            'Cavaleiro': spriteCavaleiro,
            'Arqueiro': spriteArqueiro,
        }
        spriteJogador = SPRITES_CLASSES.get(jogador.get('classe'), SPRITE_JOGADOR)
        spriteJogador = spriteJogador[quadroAnim % len(spriteJogador)]
        larguraJog = max(len(l) for l in spriteJogador)
        colJogador = centro - 34 - larguraJog // 2
        corJogador = CIANO
        if animAtiva('teleporte', 'jogador'):
            spriteJogador = quadroSpeedLines(len(spriteJogador), larguraJog)
            corJogador = BRANCO
        linhaSprite = topo - len(spriteJogador)
        for k in range(len(spriteJogador)):
            colocar(linhaSprite + k, colJogador, spriteJogador[k], corJogador)
        a = animAtiva('impacto', 'jogador')
        #qual tipo de impacto
        for tipo, desenharProjetil in (('flecha', desenharFlecha), ('bola', desenharBolaFogo)):
            anim = animAtiva(tipo, 'jogador')
            if anim:
                origem = (linhaSprite + len(spriteJogador) // 2, colJogador + larguraJog)
                if anim['acertou']:
                    # a ponta termina em cima do sprite do inimigo
                    destino = (6 + len(spriteInimigo) // 2, colInimigo + 4)
                else:
                    # errou: voa baixo e passa por baixo do inimigo
                    destino = (origem[0] - 3, colInimigo + larguraSprite + 12)
                desenharProjetil((time.time() - anim['inicio']) / anim['dur'], origem, destino)
        if a:
            desenharImpacto(a, linhaSprite + len(spriteJogador) // 2, colJogador + larguraJog // 2)
        colInfo = max(2, colunas - 29)
        linhaInfo = topo - 7
        caixa(linhaInfo, colInfo, 7, 26)
        colocar(linhaInfo + 1, colInfo + 2, (jogador['nome'] + ' - ' + jogador.get('classe', ''))[:22], BRANCO)
        barra(linhaInfo + 2, colInfo + 2, jogador)
        colocar(linhaInfo + 4, colInfo + 2, f'Pocoes: {jogador["pocoes"]}', BRANCO)
        colocar(linhaInfo + 5, colInfo + 2, f'Ataque +{jogador["ataque"]}  Defesa {jogador["defesa"]}', BRANCO)

        # caixa de texto (esquerda) e caixa de opções (direita)
        larguraMenu = 28
        larguraTexto = colunas - larguraMenu - 4
        caixa(topo, 2, 10, larguraTexto)
        caixa(topo, 2 + larguraTexto, 10, larguraMenu)

        golpes = jogador.get('golpes', GOLPES)
        if estado['fase'] == 'golpes' and estado['selGolpe'] < len(golpes):
            g = golpes[estado['selGolpe']]
            colocar(topo + 2, 5, jogador.get('prompt', 'Escolha um golpe:')[:larguraTexto - 6], BRANCO)
            colocar(topo + 4, 5, f'Dano: {g[1] + jogador["ataque"]}-{g[2] + jogador["ataque"]}', BRANCO)
            colocar(topo + 5, 5, f'Precisao: {g[3]}%', BRANCO)
        else:
            # corta a mensagem para caber dentro da caixa de texto
            colocar(topo + 2, 5, estado['msg'][:larguraTexto - 6], BRANCO)
        if estado['fase'] == 'mensagem':
            colocar(topo + 8, larguraTexto - 10, 'Enter >', CINZA)

        colMenu = 2 + larguraTexto + 4
        if estado['fase'] == 'acao':
            opcoes = [jogador.get('rotulo', 'LUTAR')] + OPCOES_FIXAS
            for k in range(len(opcoes)):
                linha = topo + 3 + (k // 2) * 3
                coluna = colMenu + (k % 2) * 11
                if k == estado['sel']:
                    colocar(linha, coluna - 2, '>', AMARELO)
                    colocar(linha, coluna, opcoes[k], BRANCO)
                else:
                    colocar(linha, coluna, opcoes[k], CINZA)
        elif estado['fase'] == 'golpes':
            nomes = [g[0] for g in jogador.get('golpes', GOLPES)] + ['Voltar']
            for k in range(len(nomes)):
                linha = topo + 2 + k * 2
                if k == estado['selGolpe']:
                    colocar(linha, colMenu - 2, '>', AMARELO)
                    colocar(linha, colMenu, nomes[k], BRANCO)
                else:
                    colocar(linha, colMenu, nomes[k], CINZA)

        # monta o quadro inteiro e escreve de uma vez (sem cls)
        saida = []
        for i in range(linhas):
            atual = None
            for j in range(colunas):
                if estilo[i][j] != atual:
                    atual = estilo[i][j]
                    saida.append(atual)
                saida.append(matriz[i][j])
            saida.append(RESET + '\n')

        WConio2.gotoxy(0, 0)
        sys.stdout.write(''.join(saida))
        sys.stdout.flush()

    # um único cls ao ENTRAR no combate (fora do loop), para apagar o resto da masmorra
    os.system('cls')

    tocarMusica()   # a música só toca durante o combate

    # descarta teclas que sobraram da tela anterior
    while WConio2.kbhit():
        WConio2.getch()

    quadroAnim = 0
    ultimoAnim = 0
    redesenhar = True
    while True:
        novo = int(time.time() / TEMPO_FRAME)
        if novo != quadroAnim:
            quadroAnim = novo
            redesenhar = True

        agora = time.time()
        vivas = [a for a in estado['anims'] if agora - a['inicio'] < a['dur']]
        if len(vivas) != len(estado['anims']):
            redesenhar = True                 # uma última vez, para limpar o efeito
        estado['anims'] = vivas
        if vivas and agora - ultimoAnim >= 0.06:
            redesenhar = True                 # ~16 quadros por segundo durante o efeito
            ultimoAnim = agora

        if redesenhar:
            desenhar()
            redesenhar = False

        if not WConio2.kbhit():
            time.sleep(0.01)
            continue

        codigo, letra = WConio2.getch()
        letra = letra.lower()
        fase = estado['fase']

        if fase == 'acao':
            sel = estado['sel']
            if letra == 'w' and sel >= 2:
                estado['sel'] -= 2
            elif letra == 's' and sel < 2:
                estado['sel'] += 2
            elif letra == 'a' and sel % 2 == 1:
                estado['sel'] -= 1
            elif letra == 'd' and sel % 2 == 0:
                estado['sel'] += 1
            elif letra == '\r':
                opcoes = [jogador.get('rotulo', 'LUTAR')] + OPCOES_FIXAS
                escolha = opcoes[sel]
                if escolha == jogador.get('rotulo', 'LUTAR'):
                    estado['fase'] = 'golpes'
                    estado['selGolpe'] = 0
                elif escolha == 'CURAR':
                    if jogador['pocoes'] <= 0:
                        estado['msg'] = 'Voce nao tem mais pocoes!'
                    elif jogador['hp'] >= jogador['hpMax']:
                        estado['msg'] = 'Sua vida ja esta cheia!'
                    else:
                        turnoJogador('curar')
                        estado['fase'] = 'mensagem'
                        proximaMensagem()
                elif escolha == 'DEFENDER':
                    turnoJogador('defender')
                    estado['fase'] = 'mensagem'
                    proximaMensagem()
                elif escolha == 'FUGIR':
                    if inimigo.get('boss'):
                        estado['msg'] = 'Nao ha como fugir do chefe!'
                    else:
                        turnoJogador('fugir')
                        estado['fase'] = 'mensagem'
                        proximaMensagem()
            redesenhar = True

        elif fase == 'golpes':
            total = len(jogador.get('golpes', GOLPES)) + 1   # +1 do 'Voltar'
            if letra == 'w' and estado['selGolpe'] > 0:
                estado['selGolpe'] -= 1
            elif letra == 's' and estado['selGolpe'] < total - 1:
                estado['selGolpe'] += 1
            elif letra == '\r':
                if estado['selGolpe'] == len(jogador.get('golpes', GOLPES)):
                    estado['fase'] = 'acao'
                    estado['msg'] = 'O que ' + jogador.get('nome', 'Heroi') + ' vai fazer?'
                else:
                    turnoJogador('golpe', jogador.get('golpes', GOLPES)[estado['selGolpe']])
                    estado['fase'] = 'mensagem'
                    proximaMensagem()
            redesenhar = True

        else:  # mensagem
            if letra == '\r' and time.time() >= estado['travaAte']:
                if not estado['fila'] and estado['resultado']:
                    pararMusica()
                    return estado['resultado']
                proximaMensagem()
                redesenhar = True
