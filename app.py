from flask import Flask, render_template, jsonify
import random  # Importado no topo para gerar os desembarques aleatórios

app = Flask(__name__)

class Elevador:
    def __init__(self):
        self.andar_atual = 1
        self.andar_minimo = 1
        self.total_andares = 15
        
        # Propriedades de Carga
        self.passageiros = 0
        self.peso_maximo = 450  # kg
        self.peso_atual = 0     
        self.fila_chamados = [] 
        self.em_emergencia = False
        self.status = "Parado"  

    def adicionar_chamado(self, andar_destino):
        """Adiciona um andar à lista de destinos se for válido."""
        if self.em_emergencia:
            return False, "Elevador em Modo de Emergência!"
        
        if self.peso_atual > self.peso_maximo:
            return False, "Excesso de peso! Remova passageiros."

        if self.andar_minimo <= andar_destino <= self.total_andares:
            if andar_destino not in self.fila_chamados and andar_destino != self.andar_atual:
                self.fila_chamados.append(andar_destino)
                return True, f"Andar {andar_destino} adicionado à fila."
        
        return False, "Andar inválido ou já solicitado."

    def atualizar_posicao_final(self, andar_destino):
        """Atualiza o andar e remove uma quantidade aleatória de pessoas."""
        if self.andar_minimo <= andar_destino <= self.total_andares:
            self.andar_atual = andar_destino
            
            # Remove o andar concluído da fila
            if andar_destino in self.fila_chamados:
                self.fila_chamados.remove(andar_destino)
            
            # --- DESEMBARQUE PARCIAL ALEATÓRIO ---
            if self.passageiros > 0:
                # Sorteia quantas pessoas vão desembarcar (entre 1 e o total atual na cabine)
                quem_desce = random.randint(1, self.passageiros)
                self.passageiros -= quem_desce
                self.peso_atual -= (quem_desce * 70)
            
            self.status = "Parado"

    def entrar_pessoa(self):
        """Adiciona uma pessoa se o elevador estiver parado e seguro."""
        
        if self.em_emergencia or len(self.fila_chamados) > 0 or self.status != "Parado":
            return False, "Portas fechadas! O elevador está em movimento."
            
        self.passageiros += 1
        self.peso_atual += 70
        return True, "Passageiro entrou."

    def sair_pessoa(self):
        """Remove uma pessoa manualmente se o elevador estiver parado."""
        if self.em_emergencia or len(self.fila_chamados) > 0 or self.status != "Parado":
            return False, "Portas fechadas! O elevador está em movimento."

        if self.passageiros > 0:
            self.passageiros -= 1
            self.peso_atual -= 70
            return True, "Passageiro saiu."
        return False, "Elevador já está vazio."

    def alternar_emergencia(self):
        """Ativa/Desativa o modo de pânico."""
        self.em_emergencia = not self.em_emergencia
        if self.em_emergencia:
            self.status = "Emergência"
            self.fila_chamados = [] 
            self.andar_atual = 1    
            self.passageiros = 0
            self.peso_atual = 0
        else:
            self.status = "Parado"


# Inicializa o objeto do elevador
elevador = Elevador()

@app.route("/")
def inicio():
    return render_template("index.html", andar=elevador.andar_atual)


# --- ROTAS DE API (Comunicação Assíncrona) ---

@app.route("/api/status")
def api_status():
    return jsonify({
        "andar_atual": elevador.andar_atual,
        "passageiros": elevador.passageiros,
        "peso_atual": elevador.peso_atual,
        "peso_maximo": elevador.peso_maximo,
        "fila": elevador.fila_chamados,
        "emergencia": elevador.em_emergencia,
        "status": elevador.status
    })

@app.route("/api/chamar/<int:andar>")
def api_chamar(andar):
    sucesso, mensagem = elevador.adicionar_chamado(andar)
    return jsonify({"sucesso": sucesso, "mensagem": mensagem}) 

@app.route("/api/chegou/<int:andar>")
def api_chegou(andar):
    elevador.atualizar_posicao_final(andar)
    return jsonify({"status": "atualizado"})

@app.route("/api/passageiro/<acao>")
def api_passageiro(acao):
    if acao == "entrar":
        sucesso, msg = elevador.entrar_pessoa()
    else:
        sucesso, msg = elevador.sair_pessoa()
    return jsonify({"sucesso": sucesso, "mensagem": msg, "peso": elevador.peso_atual, "passageiros": elevador.passageiros})

@app.route("/api/emergencia")
def api_emergencia():
    elevador.alternar_emergencia()
    return jsonify({"emergencia": elevador.em_emergencia, "status": elevador.status})


if __name__ == "__main__":
    app.run(debug=True)