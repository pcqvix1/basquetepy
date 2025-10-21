# basquete_pygame_v32_MIRA_ORIGINAL.py - Mira aponta para o Alvo Calculado (não para o cursor)
import pygame
import sys
import math
import asyncio  

# --- 1. Configurações Globais e Constantes (Mantidas) ---
LARGURA = 800
ALTURA = 600
TITULO = "Jogo de Basquete 2D - Mira Original"
FPS = 60

# Constantes de Física (DIFICULDADE AJUSTADA - V27)
GRAVIDADE = 0.55            
COEF_RESTITUICAO = 0.7      

# REGRAS DE FORÇA (MIRA ENGANADORA PROPORCIONAL - V27)
FATOR_FORCA_MIRA = 0.8      # ALTA SENSIBILIDADE (Fácil de mirar longe)
FORCA_MAXIMA = 25           
FATOR_CORRECAO_FORCA = 0.9  # A força é ligeiramente menor que a mira

TEMPO_DE_VOO_MIRA = 45 
DELAY_RESET_CHAO_MS = 1000 

# Constantes de Jogo
TENTATIVAS_INICIAIS = 10 
VELOCIDADE_ANIMACAO_PONTO = 8  
DURACAO_ANIMACAO_PONTO_FRAMES = 15 

# --- CORES MELHORADAS (Mantidas) ---
PRETO = (0, 0, 0)
BRANCO = (255, 255, 255)
MADEIRA_CLARA = (205, 133, 63)
MADEIRA_ESCURA = (139, 69, 19)
AZUL_CEU_CLARO = (135, 206, 235)
AZUL_CEU_ESCURO = (70, 130, 180)
LARANJA_BOLA = (255, 120, 0)
VERMELHO_ARO = (220, 50, 50)
CINZA_TABELA = (200, 200, 200)
VERDE_BOTAO = (50, 200, 50)
AZUL_BOTAO = (50, 50, 200)
VERMELHO_BLOQUEIO = (200, 50, 50)

# Posição Inicial
POS_INICIAL_X = 100
POS_INICIAL_Y = ALTURA - 50

# --- 2. GEOMETRIA DO CESTO GLOBAL (Mantida) ---
X_CESTO_POSTE = LARGURA - 150
Y_CESTO_TOPO = ALTURA - 300
LARGURA_TABELA = 10
ALTURA_TABELA = 100
LARGURA_ARO = 40           
ALTURA_ARO = 5
Y_ARO = Y_CESTO_TOPO + 80

X_ARO_FIM = X_CESTO_POSTE - 1
X_ARO_INICIO = X_ARO_FIM - LARGURA_ARO
X_CENTRO_ARO = X_ARO_INICIO + LARGURA_ARO / 2

# Retângulos (Mantidos)
TABELA_RECT = pygame.Rect(X_CESTO_POSTE, Y_CESTO_TOPO, LARGURA_TABELA, ALTURA_TABELA)
ALTURA_COLISAO_ARO = 5
TOPO_ARO_RECT = pygame.Rect(X_ARO_INICIO, Y_ARO, LARGURA_ARO, ALTURA_COLISAO_ARO)
POSTE_RECT = pygame.Rect(X_CESTO_POSTE - 5, Y_CESTO_TOPO + ALTURA_TABELA, 10, ALTURA - (Y_CESTO_TOPO + ALTURA_TABELA) - 10)

# --- 3. Função de Cinemática (Mantida) ---
def calcular_velocidade_para_alvo(x_bola, y_bola, x_alvo, y_alvo, gravidade, tempo_passagem):
    dx = x_alvo - x_bola
    dy = y_alvo - y_bola
    t = tempo_passagem
    vel_x = dx / t
    vel_y = (dy / t) - (0.5 * gravidade * t) 
    return vel_x, vel_y

# --- 4. CLASSE BOLA (Mantida) ---
class Bola:
    def __init__(self, x, y, raio, cor):
        self.x = float(x)
        self.y = float(y)
        self.raio = raio
        self.cor = cor
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.em_movimento = False
        self.tocar_chao = False 
        self.pontuou_agora = False 
        self.em_animacao_ponto = False
        self.frames_animacao = 0

    def desenhar(self, tela):
        posicao = (int(self.x), int(self.y)) 
        
        # Sombra
        if self.y < ALTURA - self.raio - 20:
            dist_chao = ALTURA - self.y - self.raio - 10
            deslocamento_sombra_x = min(20, dist_chao / 4)
            fator_tamanho = 1.0 - (dist_chao / ALTURA * 0.7)
            raio_sombra = int(self.raio * fator_tamanho)
            pos_sombra = (int(self.x + deslocamento_sombra_x), ALTURA - 10)
            sombra_rect = pygame.Rect(pos_sombra[0] - raio_sombra,
                                      pos_sombra[1] - raio_sombra // 4,
                                      raio_sombra * 2, raio_sombra // 2)
            sombra_surf = pygame.Surface((raio_sombra * 2, raio_sombra // 2), pygame.SRCALPHA)
            sombra_surf.fill((0, 0, 0, 0))
            alpha = max(50, 200 - int(dist_chao * 2))
            pygame.draw.ellipse(sombra_surf, (0, 0, 0, alpha), sombra_surf.get_rect())
            tela.blit(sombra_surf, sombra_rect.topleft)

        pygame.draw.circle(tela, self.cor, posicao, self.raio)
        pos_destaque = (int(self.x - self.raio * 0.4), int(self.y - self.raio * 0.4))
        pygame.draw.circle(tela, BRANCO, pos_destaque, int(self.raio * 0.3))

    def lancar(self, forca_x, forca_y):
        if not self.em_movimento:
            self.vel_x = float(forca_x)
            self.vel_y = float(forca_y)
            self.em_movimento = True
            self.tocar_chao = False 
            self.pontuou_agora = False
            self.em_animacao_ponto = False

    def reiniciar(self):
        self.x = float(POS_INICIAL_X)
        self.y = float(POS_INICIAL_Y)
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.em_movimento = False
        self.tocar_chao = False 
        self.pontuou_agora = False
        self.em_animacao_ponto = False

    def verifica_colisao_bordas(self):
        if self.x - self.raio <= 0:
            self.x = self.raio
            self.vel_x *= -COEF_RESTITUICAO 
        elif self.x + self.raio >= LARGURA:
            self.x = LARGURA - self.raio
            self.vel_x *= -COEF_RESTITUICAO 
        if self.y - self.raio <= 0:
            self.y = self.raio
            self.vel_y *= -COEF_RESTITUICAO 

    def verifica_colisao_cesto(self):
        if not self.em_movimento:
            return False
        bola_rect = pygame.Rect(self.x - self.raio, self.y - self.raio, self.raio * 2, self.raio * 2)
        ponto_marcado = False
        
        # Colisão Tabela 
        if bola_rect.colliderect(TABELA_RECT):
            if self.vel_x > 0:
                self.x = TABELA_RECT.left - self.raio
                self.vel_x *= -COEF_RESTITUICAO
                
        # Colisão Aro 
        if bola_rect.colliderect(TOPO_ARO_RECT):
            
            if self.em_movimento:
                ponto_marcado = True
                
                self.em_movimento = False 
                self.em_animacao_ponto = True 
                self.frames_animacao = 0 
                
                self.x = X_CENTRO_ARO 
                self.y = Y_ARO - self.raio
                
                if self.vel_y > 0: 
                    self.vel_y *= -COEF_RESTITUICAO
                elif self.vel_y < 0:
                    self.vel_y *= COEF_RESTITUICAO * 0.5 
                
        return ponto_marcado

    def animar_ponto(self):
        if not self.em_animacao_ponto:
            return
            
        self.frames_animacao += 1
        
        self.y += VELOCIDADE_ANIMACAO_PONTO 
        
        if self.frames_animacao >= DURACAO_ANIMACAO_PONTO_FRAMES:
            self.em_animacao_ponto = False
            self.pontuou_agora = True 
            
    def atualizar(self):
        """Aplica a física e a animação."""
        
        if self.em_animacao_ponto:
            self.animar_ponto()
            return

        if self.em_movimento:
            self.vel_y += GRAVIDADE
            self.x += self.vel_x
            self.y += self.vel_y
            
            # Colisão com o chão
            if self.y + self.raio >= ALTURA - 10: 
                self.y = ALTURA - 10 - self.raio
                self.vel_y *= -COEF_RESTITUICAO 
                self.vel_x *= COEF_RESTITUICAO * 0.95 
                
                self.tocar_chao = True 
                
                if abs(self.vel_y) < 1.5 and abs(self.vel_x) < 1.5:
                    self.vel_y = 0
                    self.vel_x = 0
                    self.em_movimento = False


# --- 5. Funções de Desenho (Mira Original) ---
def inicializar_jogo():
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption(TITULO)
    relogio = pygame.time.Clock()
    pygame.font.init()
    try:
        fonte_padrao = pygame.font.Font(None, 48)
        fonte_pequena = pygame.font.Font(None, 24)
    except:
        fonte_padrao = pygame.font.SysFont('Arial', 48)
        fonte_pequena = pygame.font.SysFont('Arial', 24)
        
    return tela, relogio, fonte_padrao, fonte_pequena

def desenhar_placar(tela, pontuacao, recorde, tentativas, fonte_padrao, fonte_pequena):
    texto_pontos = fonte_padrao.render(f"PONTOS: {pontuacao}", True, BRANCO)
    sombra_pontos = fonte_padrao.render(f"PONTOS: {pontuacao}", True, PRETO)
    tela.blit(sombra_pontos, (23, 23))
    tela.blit(texto_pontos, (20, 20))

    texto_recorde = fonte_padrao.render(f"RECORDE: {recorde}", True, BRANCO) 
    sombra_recorde = fonte_padrao.render(f"RECORDE: {recorde}", True, PRETO)
    
    pos_recorde_x = LARGURA // 2 - texto_recorde.get_width() // 2
    tela.blit(sombra_recorde, (pos_recorde_x + 3, 23))
    tela.blit(texto_recorde, (pos_recorde_x, 20))
    
    cor_tentativas = BRANCO if tentativas > 0 else VERMELHO_BLOQUEIO
    texto_tentativas = fonte_padrao.render(f"TENTATIVAS: {tentativas}", True, cor_tentativas)
    sombra_tentativas = fonte_padrao.render(f"TENTATIVAS: {tentativas}", True, PRETO)
    
    pos_x = LARGURA - texto_tentativas.get_width() - 20
    tela.blit(sombra_tentativas, (pos_x + 3, 23))
    tela.blit(texto_tentativas, (pos_x, 20))

def desenhar_ambiente(tela):
    for y in range(ALTURA):
        fator = y / ALTURA
        r = int(AZUL_CEU_CLARO[0] + (AZUL_CEU_ESCURO[0] - AZUL_CEU_CLARO[0]) * fator)
        g = int(AZUL_CEU_CLARO[1] + (AZUL_CEU_ESCURO[1] - AZUL_CEU_CLARO[1]) * fator)
        b = int(AZUL_CEU_CLARO[2] + (AZUL_CEU_ESCURO[2] - AZUL_CEU_CLARO[2]) * fator)
        pygame.draw.line(tela, (r, g, b), (0, y), (LARGURA, y))
        
    ALTURA_CHAO = 10
    altura_chao_y = ALTURA - ALTURA_CHAO
    pygame.draw.rect(tela, MADEIRA_CLARA, (0, altura_chao_y, LARGURA, ALTURA_CHAO))
    pygame.draw.line(tela, MADEIRA_ESCURA, (0, altura_chao_y), (LARGURA, altura_chao_y), 3)

    pygame.draw.rect(tela, MADEIRA_ESCURA, POSTE_RECT)
    pygame.draw.rect(tela, CINZA_TABELA, TABELA_RECT)
    pygame.draw.rect(tela, PRETO, TABELA_RECT, 2)
    pygame.draw.rect(tela, VERMELHO_ARO, TOPO_ARO_RECT)
    pygame.draw.line(tela, PRETO, (X_ARO_INICIO, Y_ARO + 5), (X_ARO_FIM, Y_ARO + 5), 2)
    for i in range(5):
        x1 = X_ARO_INICIO + i * (LARGURA_ARO // 5)
        pygame.draw.line(tela, BRANCO, (x1, Y_ARO + ALTURA_ARO), (x1 + LARGURA_ARO // 10, Y_ARO + ALTURA_ARO + 30), 1)

def desenhar_linha_mira(tela, bola: Bola, pos_rato_inicio, pos_rato_atual):
    # Mira usa FATOR_FORCA_MIRA=0.8 (Alta Sensibilidade)
    dx_arrasto = pos_rato_atual[0] - pos_rato_inicio[0]
    dy_arrasto = pos_rato_atual[1] - pos_rato_inicio[1]
    
    # x_alvo e y_alvo agora representam o ponto onde o mouse está, ajustado pela sensibilidade
    x_alvo = bola.x + dx_arrasto * FATOR_FORCA_MIRA 
    y_alvo = bola.y + dy_arrasto * FATOR_FORCA_MIRA 
    y_alvo = max(50, y_alvo)

    # A mira calcula a velocidade para atingir o x_alvo, y_alvo (com GRAVIDADE = 0.55)
    vel_x, vel_y = calcular_velocidade_para_alvo(bola.x, bola.y, x_alvo, y_alvo, GRAVIDADE, TEMPO_DE_VOO_MIRA)
    
    # === SIMULAÇÃO DA PARÁBOLA A PARTIR DO CENTRO VISUAL DA BOLA ===
    
    # Ponto de partida
    x_inicial_int, y_inicial_int = int(bola.x), int(bola.y)
    x_temp, y_temp = float(x_inicial_int), float(y_inicial_int)
    vel_x_temp, vel_y_temp = vel_x, vel_y
    
    # 1. Desenha o PONTO INICIAL (centro da bola)
    pygame.draw.circle(tela, BRANCO, (x_inicial_int, y_inicial_int), 3)
    
    # 2. Gera e Desenha os pontos subsequentes da parábola
    for t in range(1, TEMPO_DE_VOO_MIRA):
        vel_y_temp += GRAVIDADE
        x_temp += vel_x_temp
        y_temp += vel_y_temp
        
        # Para a simulação se atingir o chão
        if y_temp >= ALTURA - 10 - bola.raio:
             break
        
        # Desenha um ponto a cada 5 passos de tempo para criar a linha pontilhada
        if t % 5 == 0:
            pygame.draw.circle(tela, BRANCO, (int(x_temp), int(y_temp)), 3)
            
    # 3. Desenha o ponto vermelho final NO ALVO CALCULADO (x_alvo, y_alvo), 
    # e NÃO na posição do mouse (pos_rato_atual).
    pygame.draw.circle(tela, (255, 0, 0), (int(x_alvo), int(y_alvo)), 8, 2)

def criar_botao(tela, x, y, largura, altura, cor, texto, fonte, mouse_pos, mouse_clicado):
    botao_rect = pygame.Rect(x, y, largura, altura)
    cor_fundo = cor
    if botao_rect.collidepoint(mouse_pos):
        cor_fundo = tuple(min(255, c + 30) for c in cor) 
    
    pygame.draw.rect(tela, cor_fundo, botao_rect, border_radius=5)
    pygame.draw.rect(tela, PRETO, botao_rect, 2, border_radius=5)
    
    texto_render = fonte.render(texto, True, BRANCO) 
    texto_rect = texto_render.get_rect(center=botao_rect.center)
    tela.blit(texto_render, texto_rect)

    clicado = mouse_clicado and botao_rect.collidepoint(mouse_pos)
    return botao_rect, clicado


# --- 6. Função Principal (Loop do Jogo) ---
async def loop_principal(tela, relogio, fonte_padrao, fonte_pequena):
    jogo_a_correr = True
    pontuacao = 0
    recorde = 0 
    tentativas_restantes = TENTATIVAS_INICIAIS
    timer_reset_bola = 0 

    bola = Bola(x=POS_INICIAL_X, y=POS_INICIAL_Y, raio=20, cor=LARANJA_BOLA)
    
    a_preparar_lancamento = False
    pos_rato_inicio = (0, 0)
    
    while jogo_a_correr:
        relogio.tick(FPS)
        
        mouse_clicado = False
        
        # --- Eventos ---
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                jogo_a_correr = False
                
            if evento.type == pygame.MOUSEBUTTONDOWN:
                mouse_clicado = True
                
                if not bola.em_movimento and not bola.em_animacao_ponto and tentativas_restantes > 0:
                    pos_atual = pygame.mouse.get_pos()
                    # Apenas permite arrastar se o clique estiver perto da bola
                    if math.dist(pos_atual, (bola.x, bola.y)) < 50: 
                        a_preparar_lancamento = True
                        pos_rato_inicio = pos_atual
                        
            if evento.type == pygame.MOUSEBUTTONUP and a_preparar_lancamento:
                a_preparar_lancamento = False
                pos_rato_fim = pygame.mouse.get_pos()
                
                # FATOR_FORCA_MIRA = 0.8 (Alta Sensibilidade)
                dx_arrasto = pos_rato_fim[0] - pos_rato_inicio[0]
                dy_arrasto = pos_rato_fim[1] - pos_rato_inicio[1]
                x_alvo = bola.x + dx_arrasto * FATOR_FORCA_MIRA 
                y_alvo = bola.y + dy_arrasto * FATOR_FORCA_MIRA 
                y_alvo = max(50, y_alvo)

                # 1. Calcula a força IDEAL (que a mira previu)
                forca_x, forca_y = calcular_velocidade_para_alvo(bola.x, bola.y, x_alvo, y_alvo, GRAVIDADE, TEMPO_DE_VOO_MIRA)
                
                # 2. Aplica o fator de correção/fraqueza (FATOR_CORRECAO_FORCA = 0.9)
                forca_x *= FATOR_CORRECAO_FORCA 
                forca_y *= FATOR_CORRECAO_FORCA 
                
                forca_total = math.sqrt(forca_x**2 + forca_y**2)
                
                # 3. Limita o máximo (FORCA_MAXIMA = 25)
                if forca_total > FORCA_MAXIMA: 
                    fator_ajuste = FORCA_MAXIMA / forca_total
                    forca_x *= fator_ajuste
                    forca_y *= fator_ajuste
                    
                bola.lancar(forca_x, forca_y)
                tentativas_restantes -= 1

            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_r:
                bola.reiniciar()
                timer_reset_bola = 0
            
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_t:
                tentativas_restantes = TENTATIVAS_INICIAIS
                pontuacao = 0 
                bola.reiniciar()
                timer_reset_bola = 0
                
        # --- Lógica do Jogo ---
        
        if bola.em_movimento:
            bola.verifica_colisao_bordas() 
            
            if bola.verifica_colisao_cesto(): 
                pontuacao += 1
                recorde = max(recorde, pontuacao)
                
        bola.atualizar() 
        
        if bola.pontuou_agora:
            bola.reiniciar()
            timer_reset_bola = 0
            
        elif not bola.em_movimento and bola.tocar_chao and tentativas_restantes > 0:
            if timer_reset_bola == 0:
                timer_reset_bola = pygame.time.get_ticks() 
            
            tempo_decorrido = pygame.time.get_ticks() - timer_reset_bola
            
            if tempo_decorrido >= DELAY_RESET_CHAO_MS:
                bola.reiniciar()
                timer_reset_bola = 0 

        # --- Desenho ---
        desenhar_ambiente(tela)
        
        # Desenho dos botões
        mouse_pos = pygame.mouse.get_pos()
        LARGURA_BOTAO, ALTURA_BOTAO = 180, 40
        Y_BOTAO = ALTURA - ALTURA_BOTAO - 20
        
        X_BOTAO_JOGO = LARGURA - LARGURA_BOTAO - 20
        X_BOTAO_POS = X_BOTAO_JOGO - LARGURA_BOTAO - 10 
        
        _, clicou_reset_pos = criar_botao(tela, X_BOTAO_POS, Y_BOTAO, LARGURA_BOTAO, ALTURA_BOTAO, 
                                           AZUL_BOTAO, "RESETAR POSIÇÃO (R)", fonte_pequena, mouse_pos, mouse_clicado)
        
        if clicou_reset_pos:
            bola.reiniciar()
            timer_reset_bola = 0
            
        _, clicou_reset_jogo = criar_botao(tela, X_BOTAO_JOGO, Y_BOTAO, LARGURA_BOTAO, ALTURA_BOTAO, 
                                            VERDE_BOTAO, "RESETAR JOGO (T)", fonte_pequena, mouse_pos, mouse_clicado)
        
        if clicou_reset_jogo:
            tentativas_restantes = TENTATIVAS_INICIAIS
            pontuacao = 0 
            bola.reiniciar()
            timer_reset_bola = 0
        
        # Desenho da Mira
        if a_preparar_lancamento and not bola.em_animacao_ponto and tentativas_restantes > 0:
            pos_rato_atual = pygame.mouse.get_pos()
            desenhar_linha_mira(tela, bola, pos_rato_inicio, pos_rato_atual)
            
        bola.desenhar(tela)
        
        # Mensagem de Bloqueio (FIM DE JOGO)
        if tentativas_restantes <= 0:
            s = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            s.fill((0, 0, 0, 150)) 
            tela.blit(s, (0, 0))
            
            texto_fim = fonte_padrao.render("FIM DAS TENTATIVAS! Pressione T ou Botão.", True, BRANCO)
            texto_rect = texto_fim.get_rect(center=(LARGURA // 2, ALTURA // 2))
            tela.blit(texto_fim, texto_rect)

        desenhar_placar(tela, pontuacao, recorde, tentativas_restantes, fonte_padrao, fonte_pequena)
        
        pygame.display.flip()

        await asyncio.sleep(0) 

    pygame.quit()


# --- 7. Execução ---
if __name__ == "__main__":
    if hasattr(sys, '_MEIPASS'):
        sys._MEIPASS = '' 
        
    tela, relogio, fonte_padrao, fonte_pequena = inicializar_jogo()
    
    try:
        asyncio.run(loop_principal(tela, relogio, fonte_padrao, fonte_pequena))
    except SystemExit:
        pass