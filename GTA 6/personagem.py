import WConio2
import time

# --- cores (códigos ANSI) ---
RESET = '\033[0m'
BRANCO = '\033[97m'
AMARELO = '\033[93m'
VERMELHO = '\033[31m'
CINZA = '\033[90m'

POCOES_INICIAIS = 3
TAMANHO_NOME = 10        # máximo de letras do nome (cabe na caixa do combate)

# --- classes (mexa aqui para balancear) ---
# golpe = (nome, dano minimo, dano maximo, precisao em %)
#   Mago:      menos vida e defesa, mais dano, menor precisao
#   Cavaleiro: mais vida e defesa, dano um pouco menor, precisao um pouco maior
#   Arqueiro:  vida e defesa medias, dano medio, quase nunca erra
CLASSES = [
    {
        'nome': 'Mago',
        'hp': 30,
        'defesa': 0,
        'rotulo': 'MAGIAS',                  # texto da 1a opcao do menu de combate
        'prompt': 'Escolha uma magia:',
        'descricao': 'Muito dano, pouca vida e defesa. Erra mais.',
        'golpes': [
            ('Faisca Arcana', 4, 9, 85),
            ('Raio de Gelo', 9, 13, 70),
            ('Bola de Fogo', 19, 23, 50),
        ],
    },
    {
        'nome': 'Cavaleiro',
        'hp': 55,
        'defesa': 2,
        'rotulo': 'GOLPES',
        'prompt': 'Escolha um golpe:',
        'descricao': 'Muita vida e defesa. Dano um pouco menor.',
        'golpes': [
            ('Corte', 5, 7, 90),
            ('Estocada', 8, 11, 80),
            ('Golpe Pesado', 12, 16, 60),
        ],
    },
    {
        'nome': 'Arqueiro',
        'hp': 40,
        'defesa': 1,
        'rotulo': 'ARCO',
        'prompt': 'Escolha um tiro:',
        'descricao': 'Vida, defesa e dano medios. Quase nunca erra.',
        'golpes': [
            ('Tiro Rapido', 3, 5, 100),
            ('Tiro Certeiro', 5, 8, 97),
            ('Flecha Pesada', 7, 10, 92),
        ],
    },
]


def novoPersonagem(classe, nome):
    return {
        'nome': nome,
        'classe': classe['nome'],
        'hp': classe['hp'],
        'hpMax': classe['hp'],
        'pocoes': POCOES_INICIAIS,
        'ataque': 0,                      # bônus de dano (espadas)
        'defesa': classe['defesa'],
        'golpes': list(classe['golpes']),
        'rotulo': classe['rotulo'],
        'prompt': classe['prompt'],
        'masmorras': 0,                   # masmorras concluídas sem morrer
    }


# --- desenho ---
def renderizar(colunas, linhas, elementos):
    """elementos: lista de (linha, texto, cor, coluna). coluna None = centralizado."""
    matriz = [[' '] * colunas for _ in range(linhas)]
    estilo = [[RESET] * colunas for _ in range(linhas)]

    for i in range(linhas):
        for j in range(colunas):
            if i == 0 or i == linhas - 1:
                matriz[i][j] = '-'
                estilo[i][j] = VERMELHO
            elif j == 0 or j == colunas - 1:
                matriz[i][j] = '|'
                estilo[i][j] = VERMELHO
    for (i, j) in [(0, 0), (0, colunas - 1), (linhas - 1, 0), (linhas - 1, colunas - 1)]:
        matriz[i][j] = '+'

    for (linha, texto, cor, coluna) in elementos:
        if coluna is None:
            coluna = (colunas - len(texto)) // 2
        if not (0 <= linha < linhas):
            continue
        for c in range(len(texto)):
            j = coluna + c
            if 0 < j < colunas - 1:
                matriz[linha][j] = texto[c]
                estilo[linha][j] = cor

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


def limparTeclas():
    while WConio2.kbhit():
        WConio2.getch()


# --- telas ---
def escolherClasse(colunas, linhas):
    """Devolve o índice da classe escolhida, ou None se o jogador escolher Voltar."""
    nomes = [c['nome'] for c in CLASSES] + ['Voltar']
    sel = 0
    redesenhar = True
    limparTeclas()

    while True:
        if redesenhar:
            elementos = [(4, 'CRIACAO DE PERSONAGEM', AMARELO, None),
                         (6, 'Escolha sua classe:', BRANCO, None)]
            larguraMax = max(len(n) for n in nomes)
            col = (colunas - larguraMax) // 2
            for k in range(len(nomes)):
                linha = 9 + k * 2
                if k == sel:
                    elementos.append((linha, '>', AMARELO, col - 3))
                    elementos.append((linha, nomes[k], BRANCO, col))
                else:
                    elementos.append((linha, nomes[k], CINZA, col))

            if sel < len(CLASSES):
                c = CLASSES[sel]
                # Usa o mesmo sprite do combate, mas somente o primeiro quadro
                # da animacao: assim o personagem fica completamente parado.
                import combate
                sprite = combate.obterSpriteParado(c['nome'])
                inicioSprite = 17
                for k, linhaSprite in enumerate(sprite):
                    elementos.append((inicioSprite + k, linhaSprite, AMARELO, None))

                inicioInfo = max(29, inicioSprite + len(sprite) + 1)
                elementos.append((inicioInfo, c['nome'], BRANCO, None))
                elementos.append((inicioInfo + 1, f'Vida: {c["hp"]}    Defesa: {c["defesa"]}', BRANCO, None))
                elementos.append((inicioInfo + 2, c['descricao'], CINZA, None))
                elementos.append((inicioInfo + 4, c['rotulo'] + ':', BRANCO, None))
                for k in range(len(c['golpes'])):
                    n, mn, mx, pr = c['golpes'][k]
                    elementos.append((inicioInfo + 5 + k, f'{n:<14}Dano {mn:>2}-{mx:<2} Acerto {pr:>3}%', BRANCO, None))

            elementos.append((linhas - 3, 'W/S: Mover   Enter: Escolher', CINZA, None))
            renderizar(colunas, linhas, elementos)
            redesenhar = False

        if not WConio2.kbhit():
            time.sleep(0.01)
            continue

        codigo, letra = WConio2.getch()
        letra = letra.lower()
        if letra == 'w' and sel > 0:
            sel -= 1
            redesenhar = True
        elif letra == 's' and sel < len(nomes) - 1:
            sel += 1
            redesenhar = True
        elif letra == '\r':
            if sel == len(CLASSES):
                return None
            return sel


def pedirNome(colunas, linhas, classe):
    """Devolve o nome digitado, ou None se o jogador apertar Esc."""
    nome = ''
    redesenhar = True
    limparTeclas()

    while True:
        if redesenhar:
            elementos = [
                (4, 'CRIACAO DE PERSONAGEM', AMARELO, None),
                (8, f'Classe: {classe["nome"]}', BRANCO, None),
                (12, 'Digite o nome do seu personagem:', BRANCO, None),
                (15, '> ' + nome + '_', AMARELO, None),
                (linhas - 4, f'Ate {TAMANHO_NOME} letras. Se deixar vazio, o nome sera Heroi.', CINZA, None),
                (linhas - 3, 'Enter: Confirmar   Backspace: Apagar   Esc: Voltar', CINZA, None),
            ]
            renderizar(colunas, linhas, elementos)
            redesenhar = False

        if not WConio2.kbhit():
            time.sleep(0.01)
            continue

        codigo, letra = WConio2.getch()
        if letra == '\r':
            return nome.strip() or 'Heroi'
        elif letra == '\x1b':
            return None
        elif letra == '\x08':
            nome = nome[:-1]
            redesenhar = True
        elif len(letra) == 1 and (letra.isalnum() or letra == ' ') and len(nome) < TAMANHO_NOME:
            nome += letra
            redesenhar = True


def criar(colunas, linhas):
    """Fluxo completo: escolhe a classe, digita o nome. Devolve o personagem ou None (voltou)."""
    while True:
        indice = escolherClasse(colunas, linhas)
        if indice is None:
            return None
        nome = pedirNome(colunas, linhas, CLASSES[indice])
        if nome is None:
            continue                    # Esc: volta para a escolha de classe
        return novoPersonagem(CLASSES[indice], nome)