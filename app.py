from flask import Flask, render_template, jsonify
import random

app = Flask(__name__)

# ==========================================
# 1. CLASSE MÃE (BASE)
# ==========================================
class Elevador:
    def __init__(self, nome, peso_maximo, peso_unidade):
        self.tipo = nome
        self.andar_atual = 1
        self.andar_minimo = 1
        self.total_andares = 15
        
        self.peso_maximo = peso_maximo  
        self.peso_unidade = peso_unidade 
        
        self.passageiros = 0 
        self.peso_atual = 0     
        self.fila_chamados = [] 
        self.em_emergencia = False
        self.status = "Parado"  

    def calcular_custo(self, andar_destino):
        """Calcula a distância física até o andar solicitado."""
        if self.em_emergencia or self.peso_atual > self.peso_maximo:
            return 999  # Inviável se estiver quebrado ou cheio
        
        # O custo base é a quantidade de andares de distância
        custo_distancia = abs(self.andar_atual - andar_destino)
        
        # Se o elevador já tiver coisas na fila, adiciona uma pequena penalidade por estar ocupado
        custo_fila = len(self.fila_chamados) * 2
        
        return custo_distancia + custo_fila

    def adicionar_chamado(self, andar_destino):
        if self.andar_minimo <= andar_destino <= self.total_andares:
            if andar_destino not in self.fila_chamados and andar_destino != self.andar_atual:
                self.fila_chamados.append(andar_destino)
                return True, f"{self.tipo} enviado ao andar {andar_destino}."
        return False, "Operação inválida."

    def atualizar_posicao_final(self, andar_destino):
        if self.andar_minimo <= andar_destino <= self.total_andares:
            self.andar_atual = andar_destino
            if andar_destino in self.fila_chamados:
                self.fila_chamados.remove(andar_destino)
            if self.passageiros > 0:
                quem_desce = random.randint(1, self.passageiros)
                self.passageiros -= quem_desce
                self.peso_atual -= (quem_desce * self.peso_unidade)
            self.status = "Parado"

    def entrar_pessoa(self):
        if self.em_emergencia or len(self.fila_chamados) > 0 or self.status != "Parado":
            return False, "Aguarde o elevador parar."
        self.passageiros += 1
        self.peso_atual += self.peso_unidade
        return True, "Entrada liberada."

    def sair_pessoa(self):
        if self.em_emergencia or len(self.fila_chamados) > 0 or self.status != "Parado":
            return False, "Aguarde o elevador parar."
        if self.passageiros > 0:
            self.passageiros -= 1
            self.peso_atual -= self.peso_unidade
            return True, "Saída liberada."
        return False, "Vazio."

    def alternar_emergencia(self):
        self.em_emergencia = not self.em_emergencia
        if self.em_emergencia:
            self.status = "Emergência"
            self.fila_chamados = [] 
            self.andar_atual = 1    
            self.passageiros = 0
            self.peso_atual = 0
        else:
            self.status = "Parado"


# ==========================================
# 2. SUBCLASSES (POLIMORFISMO DE PRIORIDADE)
# ==========================================
class ElevadorResidencial(Elevador):
    def __init__(self, nome):
        super().__init__(nome=nome, peso_maximo=450, peso_unidade=70)


class ElevadorCarga(Elevador):
    def __init__(self, nome):
        super().__init__(nome=nome, peso_maximo=2000, peso_unidade=300)

    # POLIMORFISMO AQUI: Sobrescrevemos o cálculo de custo para o elevador de carga.
    # Por ser pesado e lento, ele adiciona uma "penalidade" de 8 andares extras no cálculo.
    # Isso faz com que o sistema prefira os residenciais, chamando a carga apenas se ela estiver muito perto ou se os outros estiverem ocupados.
    def calcular_custo(self, andar_destino):
        custo_base = super().calcular_custo(andar_destino)
        if custo_base == 999:
            return 999
        
        penalidade_carga_lenta = 8
        return custo_base + penalidade_carga_lenta


# Instâncias dos 3 elevadores rodando juntos
elevadores = [
    ElevadorResidencial("Residencial A"),
    ElevadorResidencial("Residencial B"),
    ElevadorCarga("Carga Pesada")
]


# ==========================================
# 3. ROTAS FLASK
# ==========================================
@app.route("/")
def inicio():
    return render_template("index.html")

@app.route("/api/status")
def api_status():
    lista_status = []
    for idx, el in enumerate(elevadores):
        lista_status.append({
            "id": idx,
            "tipo": el.tipo,
            "andar_atual": el.andar_atual,
            "passageiros": el.passageiros,
            "peso_atual": el.peso_atual,
            "peso_maximo": el.peso_maximo,
            "fila": el.fila_chamados,
            "emergencia": el.em_emergencia,
            "status": el.status
        })
    return jsonify(lista_status)



@app.route("/api/chamar_melhor/<int:andar>/<tipo_chamada>")
def api_chamar_melhor(andar, tipo_chamada):
    melhor_elevador = None
    menor_custo = 999
    
    for el in elevadores:
        # SEPARAÇÃO DE RESPONSABILIDADES:
        if tipo_chamada == "carga" and not isinstance(el, ElevadorCarga):
            continue  # Pula os residenciais se a chamada for de carga
        if tipo_chamada == "comum" and isinstance(el, ElevadorCarga):
            continue  # Pula o de carga se a chamada for comum
            
        custo = el.calcular_custo(andar)
        if custo < menor_custo:
            menor_custo = custo
            melhor_elevador = el
            
    if melhor_elevador and menor_custo < 999:
        sucesso, mensagem = melhor_elevador.adicionar_chamado(andar)
        return jsonify({"sucesso": sucesso, "mensagem": mensagem})
        
    return jsonify({"sucesso": False, "mensagem": "Nenhum elevador deste tipo disponível."})
@app.route("/api/chegou/<int:id_elevador>/<int:andar>")
def api_chegou(id_elevador, andar):
    elevadores[id_elevador].atualizar_posicao_final(andar)
    return jsonify({"status": "atualizado"})

@app.route("/api/passageiro/<int:id_elevador>/<acao>")
def api_passageiro(id_elevador, acao):
    if acao == "entrar":
        sucesso, msg = elevadores[id_elevador].entrar_pessoa()
    else:
        sucesso, msg = elevadores[id_elevador].sair_pessoa()
    return jsonify({"sucesso": sucesso, "mensagem": msg})

@app.route("/api/emergencia/<int:id_elevador>")
def api_emergencia(id_elevador):
    elevadores[id_elevador].alternar_emergencia()
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True)