VERMELHO = '\033[31m'

# escolha o estilo: (horizontal, vertical, canto sup. esq., sup. dir., inf. esq., inf. dir.)
ESTILOS = {
    'duplo': ('═', '║', '╔', '╗', '╚', '╝'),
    'simples': ('─', '│', '┌', '┐', '└', '┘'),
    'bloco': ('█', '█', '█', '█', '█', '█'),     # quadrado cheio, mais grosso
}
ESTILO_ATUAL = 'bloco'
COR_BORDA = VERMELHO


def desenharBorda(matriz, estilo, colunas, linhas):
    h, v, se, sd, ie, id_ = ESTILOS[ESTILO_ATUAL]
    for i in range(linhas):
        for j in range(colunas):
            if i == 0 or i == linhas - 1:
                matriz[i][j] = h
                estilo[i][j] = COR_BORDA
            elif j == 0 or j == colunas - 1:
                matriz[i][j] = v
                estilo[i][j] = COR_BORDA
    matriz[0][0] = se
    matriz[0][colunas - 1] = sd
    matriz[linhas - 1][0] = ie
    matriz[linhas - 1][colunas - 1] = id_