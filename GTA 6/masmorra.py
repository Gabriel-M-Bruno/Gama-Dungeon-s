import WConio2
import random
import time
import combate
import personagem
import os
import pygame

PASTA = os.path.dirname(os.path.abspath(__file__))

from PIL import Image

def carregarImagem(nomeArquivo, largura=20, limite=30):
    img = Image.open(os.path.join(PASTA, nomeArquivo)).convert('L')

    # corta a margem preta em volta do desenho
    caixa = img.point(lambda v: 255 if v > 60 else 0).getbbox()
    img = img.crop(caixa)

    # cada caractere braille = 2 colunas x 4 linhas de pontos
    pw = largura * 2
    ph = round(img.height * pw / img.width)
    ph += (-ph) % 4                       # altura múltipla de 4
    img = img.resize((pw, ph), Image.BOX)
    px = img.load()

    # posição de cada ponto dentro do caractere braille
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

# --- cores (códigos ANSI) ---
RESET = '\033[0m'
BRANCO = '\033[97m'
AMARELO = '\033[93m'
VERMELHO = '\033[31m'
VERDE = '\033[92m'
ROXO = '\033[95m'
CINZA = '\033[90m'
AZUL = '\033[94m'

# --- configurações (mexa aqui para balancear) ---
SALAS_ANTES_DO_BOSS = 5      # quantas salas sorteadas antes do chefe
CHANCE_SALA_INIMIGOS = 70    # o resto (20%) é sala de baús
CHANCE_MIMICO = 25           # % de um baú ser mímico
RECUPERACAO_VITORIA = 8      # vida recuperada ao vencer um inimigo comum
POCOES_INICIAIS = personagem.POCOES_INICIAIS
BONUS_BOSS = 2               # o item do chefe vem com +2 em cima do valor normal
DIFICULDADE_POR_MASMORRA = 0.2   # +20% de vida e dano dos inimigos a cada masmorra concluída

# --- itens: chave -> (nome, atributo que aumenta, valor) ---
ITENS = {
    'espada':   ('Espada',   'ataque', 2),       # Cavaleiro
    'orbe':     ('Orbe',     'ataque', 2),       # Mago
    'cajado':   ('Cajado',   'ataque', 2),       # Mago
    'arco':     ('Arco',     'ataque', 2),       # Arqueiro
    'escudo':   ('Escudo',   'defesa', 1),
    'armadura': ('Armadura', 'defesa', 3),
}
ARMAS_POR_CLASSE = {
    'Mago': ['orbe', 'cajado'],
    'Cavaleiro': ['espada'],
    'Arqueiro': ['arco'],
}
MARCAS_SPRITE = ('escudo', 'orbe', 'cajado', 'arco')   # itens que mudam o sprite
ROTULO = {'ataque': 'de dano', 'defesa': 'de defesa'}

# --- sprites ---
SPRITE_SLIME     = combate.carregarFrames('sprite/slime.png',     largura=20, corte=1.0)
SPRITE_ESQUELETO = combate.carregarFrames('sprite/esqueleto.png', largura=24, corte=0.55)
SPRITE_MIMICO    = combate.carregarFrames('sprite/mimico.png',    largura=24, corte=0.6)
SPRITE_BOSS      = combate.carregarFrames('sprite/rei.png',       largura=40, corte=1.0)

# --- jogador: criado na tela de seleção de classe ---
jogador = {}


# --- dificuldade ---
def escala():
    """Multiplicador de vida/dano dos inimigos: sobe a cada masmorra concluída sem morrer."""
    return 1 + DIFICULDADE_POR_MASMORRA * jogador.get('masmorras', 0)

def escalar(inimigo):
    e = escala()
    inimigo['hp'] = inimigo['hpMax'] = max(1, round(inimigo['hp'] * e))
    inimigo['danoMin'] = max(1, round(inimigo['danoMin'] * e))
    inimigo['danoMax'] = max(inimigo['danoMin'], round(inimigo['danoMax'] * e))
    return inimigo


# --- inimigos (valores da primeira masmorra) ---
def criarSlime():
    # menos vida e menos dano que o esqueleto
    return {'nome': 'Slime', 'hp': 28, 'hpMax': 28, 'danoMin': 4, 'danoMax': 6,
            'sprite': SPRITE_SLIME, 'cor': VERDE}

def criarEsqueleto():
    return {'nome': 'Esqueleto', 'hp': 40, 'hpMax': 40, 'danoMin': 4, 'danoMax': 6,
            'sprite': SPRITE_ESQUELETO, 'cor': BRANCO}

def criarMimico():
    return {'nome': 'Mimico', 'hp': 45, 'hpMax': 45, 'danoMin': 4, 'danoMax': 8,
            'sprite': SPRITE_MIMICO, 'cor': ROXO}

def criarBoss():
    return {'nome': 'Rei Slime', 'hp': 100, 'hpMax': 100, 'danoMin': 10, 'danoMax': 14,
            'sprite': SPRITE_BOSS, 'cor':AZUL , 'boss': True}


# --- tela genérica de texto / menu ---
def tela(colunas, linhas, titulo, textos, opcoes=None, corTitulo=AMARELO):
    """Desenha uma tela. Com 'opcoes', o jogador escolhe com w/s + Enter e recebe o índice.
    Sem 'opcoes', espera Enter e devolve 0."""
    matriz = [[' '] * colunas for _ in range(linhas)]
    estilo = [[RESET] * colunas for _ in range(linhas)]

    def colocar(linha, coluna, texto, cor=BRANCO):
        if not (0 <= linha < linhas):
            return
        for c in range(len(texto)):
            j = coluna + c
            if 0 < j < colunas - 1:
                matriz[linha][j] = texto[c]
                estilo[linha][j] = cor

    def centralizar(linha, texto, cor=BRANCO):
        colocar(linha, (colunas - len(texto)) // 2, texto, cor)

    def desenhar(sel):
        for i in range(linhas):
            for j in range(colunas):
                matriz[i][j] = ' '
                estilo[i][j] = RESET
        for i in range(linhas):
            for j in range(colunas):
                if i == 0 or i == linhas - 1:
                    matriz[i][j] = '═'
                    estilo[i][j] = VERMELHO
                elif j == 0 or j == colunas - 1:
                    matriz[i][j] = '║'
                    estilo[i][j] = VERMELHO
        matriz[0][0] = '╔'
        matriz[0][colunas - 1] = '╗'
        matriz[linhas - 1][0] = '╚'
        matriz[linhas - 1][colunas - 1] = '╝'

        centralizar(4, titulo, corTitulo)
        for k in range(len(textos)):
            centralizar(8 + k, textos[k], BRANCO)

        if opcoes:
            primeira = 8 + len(textos) + 2
            larguraMax = max(len(o) for o in opcoes)
            coluna = (colunas - larguraMax) // 2
            for k in range(len(opcoes)):
                if k == sel:
                    colocar(primeira + k * 2, coluna - 3, '>', AMARELO)
                    colocar(primeira + k * 2, coluna, opcoes[k], BRANCO)
                else:
                    colocar(primeira + k * 2, coluna, opcoes[k], CINZA)
            centralizar(linhas - 3, 'W/S: Mover   Enter: Escolher', CINZA)
        else:
            centralizar(linhas - 3, 'Enter: Continuar', CINZA)

        saida = ''
        for i in range(linhas):
            atual = None
            for j in range(colunas):
                if estilo[i][j] != atual:
                    atual = estilo[i][j]
                    saida += atual
                saida += matriz[i][j]
            saida += RESET + '\n'
        WConio2.gotoxy(0, 0)
        print(saida, end='')

    while WConio2.kbhit():          # descarta teclas que sobraram
        WConio2.getch()

    sel = 0
    desenhar(sel)
    while True:
        if not WConio2.kbhit():
            time.sleep(0.01)
            continue
        codigo, letra = WConio2.getch()
        letra = letra.lower()
        if opcoes:
            if letra == 'w' and sel > 0:
                sel -= 1
                desenhar(sel)
            elif letra == 's' and sel < len(opcoes) - 1:
                sel += 1
                desenhar(sel)
            elif letra == '\r':
                return sel
        elif letra == '\r':
            return 0


# --- letras grandes para a tela de morte (5 linhas de altura) ---
FONTE = {
    'V': ['█   █', '█   █', '█   █', ' █ █ ', '  █  '],
    'O': [' ███ ', '█   █', '█   █', '█   █', ' ███ '],
    'C': [' ████', '█    ', '█    ', '█    ', ' ████'],
    'E': ['█████', '█    ', '████ ', '█    ', '█████'],
    'M': ['█   █', '██ ██', '█ █ █', '█   █', '█   █'],
    'R': ['████ ', '█   █', '████ ', '█  █ ', '█   █'],
    'U': ['█   █', '█   █', '█   █', '█   █', ' ███ '],
    ' ': ['     ', '     ', '     ', '     ', '     '],
}
DURACAO_MORTE = 3.5      # segundos que a tela de morte fica aparecendo (Enter pula)


def textoGrande(palavra, escala):
    """Monta a palavra com a fonte grande. escala = quantas vezes aumentar (largura e altura)."""
    resultado = []
    for r in range(5):
        linha = ' '.join(FONTE[ch][r] for ch in palavra)
        linha = ''.join(c * escala for c in linha)
        resultado.extend([linha] * escala)
    return resultado


def telaMorte(colunas, linhas):
    """'VOCE MORREU' bem grande, numa linha só, no meio da tela. Some sozinho depois de alguns segundos."""
    frase = 'VOCE MORREU'
    bloco = None
    for tamanho in (2, 1):           # usa o maior tamanho que cabe na janela
        candidato = textoGrande(frase, tamanho)
        if len(candidato[0]) <= colunas - 4 and len(candidato) <= linhas - 4:
            bloco = candidato
            break
    if bloco is None:
        bloco = [frase]              # janela muito estreita: usa texto normal
    topo = (linhas - len(bloco)) // 2

    matriz = [[' '] * colunas for _ in range(linhas)]
    estilo = [[RESET] * colunas for _ in range(linhas)]

    for i in range(linhas):
        for j in range(colunas):
            if i == 0 or i == linhas - 1:
                matriz[i][j] = '═'
                estilo[i][j] = VERMELHO
            elif j == 0 or j == colunas - 1:
                matriz[i][j] = '║'
                estilo[i][j] = VERMELHO
    matriz[0][0] = '╔'
    matriz[0][colunas - 1] = '╗'
    matriz[linhas - 1][0] = '╚'
    matriz[linhas - 1][colunas - 1] = '╝'

    for k in range(len(bloco)):
        texto = bloco[k]
        coluna = (colunas - len(texto)) // 2
        for c in range(len(texto)):
            j = coluna + c
            if texto[c] != ' ' and 0 < j < colunas - 1:
                matriz[topo + k][j] = texto[c]
                estilo[topo + k][j] = VERMELHO

    saida = ''
    for i in range(linhas):
        atual = None
        for j in range(colunas):
            if estilo[i][j] != atual:
                atual = estilo[i][j]
                saida += atual
            saida += matriz[i][j]
        saida += RESET + '\n'

    while WConio2.kbhit():          # descarta teclas que sobraram do combate
        WConio2.getch()
    WConio2.gotoxy(0, 0)
    print(saida, end='')

    fim = time.time() + DURACAO_MORTE
    while time.time() < fim:
        if WConio2.kbhit():
            codigo, letra = WConio2.getch()
            if letra == '\r':
                break
        time.sleep(0.01)
    while WConio2.kbhit():
        WConio2.getch()


def statusTexto():
    return [f'{jogador["nome"]} - {jogador["classe"]}   Masmorra {jogador.get("masmorras", 0) + 1}',
            f'Vida: {jogador["hp"]}/{jogador["hpMax"]}   Pocoes: {jogador["pocoes"]}',
            f'Ataque: +{jogador["ataque"]}   Defesa: {jogador["defesa"]}']


def itensDisponiveis():
    # Cada classe encontra suas armas, além de escudo e armadura.
    return ARMAS_POR_CLASSE[jogador['classe']] + ['escudo', 'armadura']

def aplicarItem(chave, extra=0):
    """Aplica o item no jogador e devolve (nome, atributo, total ganho)."""
    nome, atributo, valor = ITENS[chave]
    total = valor + extra
    jogador[atributo] += total
    if chave in MARCAS_SPRITE:
        jogador[chave] = True             # lembra que tem o item (muda o sprite)
    return nome, atributo, total


# --- salas ---
def salaInimigos(colunas, linhas, numero):
    inimigo = escalar(random.choice([criarEsqueleto,criarSlime])())
    tela(colunas, linhas, f'SALA {numero}: INIMIGOS',
         [f'Um {inimigo["nome"]} bloqueia o caminho!', ''] + statusTexto())

    resultado = combate.iniciar(colunas, linhas, jogador, inimigo)
    if resultado == 'perdeu':
        return 'morreu'
    if resultado == 'venceu':
        antes = jogador['hp']
        jogador['hp'] = min(jogador['hpMax'], jogador['hp'] + RECUPERACAO_VITORIA)
        tela(colunas, linhas, 'VITORIA!',
             [f'Voce derrotou o {inimigo["nome"]}!',
              f'Descansou e recuperou {jogador["hp"] - antes} de vida.', ''] + statusTexto())
    return 'ok'


def salaBaus(colunas, linhas, numero):
    quantidade = random.randint(2,4)
    abertos = [False] * quantidade

    while True:
        opcoes = [f'Bau {i + 1}' + (' (aberto)' if abertos[i] else '') for i in range(quantidade)]
        opcoes.append('Seguir adiante')
        escolha = tela(colunas, linhas, f'SALA {numero}: BAUS',
                       ['Voce encontrou alguns baus.', 'Qual deles quer investigar?', ''] + statusTexto(),
                       opcoes)
        if escolha == quantidade:
            return 'ok'
        if abertos[escolha]:
            continue
        abertos[escolha] = True

        if random.randint(1,100) <= CHANCE_MIMICO:
            tela(colunas, linhas, 'É UM MIMICO!',
                 ['O bau ganhou vida e atacou!'], corTitulo=VERMELHO)
            resultado = combate.iniciar(colunas, linhas, jogador, escalar(criarMimico()))
            if resultado == 'perdeu':
                return 'morreu'
        else:
            chave = random.choice(itensDisponiveis())
            nome, atributo, total = aplicarItem(chave)
            tela(colunas, linhas, 'BAU ABERTO',
                 [f'Voce encontrou: {nome}!', f'+{total} {ROTULO[atributo]}', ''] + statusTexto())


def salaBoss(colunas, linhas):
    jogador['hp'] = jogador['hpMax']
    jogador['pocoes'] = POCOES_INICIAIS
    tela(colunas, linhas, 'SALA DO CHEFE',
         ['Uma presenca terrivel preenche o ar...',
          'Voce descansa e recupera vida e pocoes.',
          'O Rei Slime aparece!', ''] + statusTexto(),
         corTitulo=VERMELHO)

    resultado = combate.iniciar(colunas, linhas, jogador, escalar(criarBoss()))
    if resultado == 'perdeu':
        return 'morreu'

    chave = random.choice(itensDisponiveis())
    nome, atributo, total = aplicarItem(chave, BONUS_BOSS)
    tela(colunas, linhas, 'CHEFE DERROTADO!',
         ['Voce derrotou o Rei Slime!', '',
          f'Recompensa: {nome} (bonus do chefe)',
          f'+{total} {ROTULO[atributo]}', ''] + statusTexto())
    return 'venceu'


def explorar(colunas, linhas):
    jogador['hp'] = jogador['hpMax']
    jogador['pocoes'] = POCOES_INICIAIS

    for numero in range(1, SALAS_ANTES_DO_BOSS + 1):
        if random.randint(1, 100) <= CHANCE_SALA_INIMIGOS:
            resultado = salaInimigos(colunas, linhas, numero)
        else:
            resultado = salaBaus(colunas, linhas, numero)
        if resultado == 'morreu':
            return 'morreu'

    return salaBoss(colunas, linhas)

HISTORIA = [
    'Você atravessou os portões da Torre.',
    'Aqui, a morte não é o fim, mas o destino daqueles que não são dignos de alcançar o topo.',
    'Cada andar guarda um novo pesadelo.',
    'Não há caminho de volta.',
    'Que sua coragem seja maior que seu medo...',
    'pois a torre já sabe que você chegou.',
]

VELOCIDADE_DIGITACAO = 0.08    # segundos entre cada letra
PAUSA_ENTRE_LINHAS = 0.7       # segundos entre uma frase e a próxima


def desenharMoldura(colunas, linhas):
    os.system('cls')
    topo = '╔' + '═' * (colunas - 2) + '╗'
    meio = '║' + ' ' * (colunas - 2) + '║'
    base = '╚' + '═' * (colunas - 2) + '╝'
    quadro = topo + '\n' + '\n'.join([meio] * (linhas - 2)) + '\n' + base
    WConio2.gotoxy(0, 0)
    print(VERMELHO + quadro + RESET, end='', flush=True)


def historia(colunas, linhas, falas):
    desenharMoldura(colunas, linhas)
    while WConio2.kbhit():                 # descarta teclas que sobraram
        WConio2.getch()

    # carrega o som aqui dentro, porque o mixer só liga depois que o jogo.py abre
    try:
        somDigitando = pygame.mixer.Sound(os.path.join(PASTA, 'soundtrack', 'digitar.mp3'))
        somDigitando.set_volume(0.4)       # 0.0 a 1.0
    except Exception:
        somDigitando = None                # sem o arquivo, o jogo segue sem som

    # bloco centralizado na vertical: frases com 1 linha em branco entre elas + aviso
    altura = len(falas) * 2 + 1
    inicio = (linhas - altura) // 2

    pular = False
    for k, fala in enumerate(falas):
        WConio2.gotoxy((colunas - len(fala)) // 2, inicio + k * 2)
        print(BRANCO, end='', flush=True)

        if somDigitando and not pular:
            somDigitando.play(loops=-1)    # repete enquanto a frase é digitada

        for letra in fala:
            print(letra, end='', flush=True)
            if WConio2.kbhit():            # qualquer tecla mostra o resto de uma vez
                WConio2.getch()
                pular = True
                if somDigitando:
                    somDigitando.stop()
            if not pular:
                time.sleep(VELOCIDADE_DIGITACAO)

        if somDigitando:
            somDigitando.fadeout(150)      # para suave no fim da frase
        print(RESET, end='', flush=True)
        if not pular:
            time.sleep(PAUSA_ENTRE_LINHAS)

    aviso = '(aperte Enter para continuar)'
    WConio2.gotoxy((colunas - len(aviso)) // 2, inicio + len(falas) * 2)
    print(CINZA + aviso + RESET, end='', flush=True)

    while WConio2.kbhit():                 # evita que o Enter usado para pular conte aqui
        WConio2.getch()
    while True:
        if WConio2.kbhit():
            codigo, letra = WConio2.getch()
            if letra == '\r':
                return
        time.sleep(0.01)


# --- ligação com o menu inicial (Novo jogo / Continuar) ---
def podeContinuar():
    """True quando existe um personagem que já concluiu pelo menos uma masmorra."""
    return bool(jogador) and jogador.get('masmorras', 0) > 0


def jogarMasmorra(colunas, linhas, intro=True):
    """Uma masmorra completa com o personagem atual. Cuida da morte e da conclusão."""
    if intro:
        tela(colunas, linhas, f'MASMORRA {jogador.get("masmorras", 0) + 1}',
             ['Voce entra na masmorra...',
              'Cada masmorra concluida deixa os inimigos mais fortes.', ''] + statusTexto())

    resultado = explorar(colunas, linhas)

    if resultado == 'morreu':
        telaMorte(colunas, linhas)       # texto grande no meio; some sozinho e volta ao menu
        jogador.clear()                  # personagem perdido: 'Continuar' volta a ficar apagado
        return

    jogador['masmorras'] = jogador.get('masmorras', 0) + 1   # libera o 'Continuar' no menu
    tela(colunas, linhas, 'MASMORRA CONCLUIDA!',
         ['Voce saiu vivo da masmorra!', 'Seus itens foram guardados.',
          "Escolha 'Continuar' no menu para a proxima, mais dificil.", ''] + statusTexto())


def novoJogo(colunas, linhas):
    """Botão 'Novo jogo': cria um personagem novo (apaga o antigo), conta a história e entra na masmorra."""
    novo = personagem.criar(colunas, linhas)
    if novo is None:
        return                           # voltou sem criar: o personagem antigo (se houver) fica
    novo.setdefault('masmorras', 0)
    jogador.clear()
    jogador.update(novo)

    historia(colunas, linhas, HISTORIA)
    jogarMasmorra(colunas, linhas, intro=False)


def continuar(colunas, linhas):
    """Botão 'Continuar': nova masmorra, mais difícil, com o mesmo personagem."""
    if not podeContinuar():
        return
    jogarMasmorra(colunas, linhas)