from flask import Flask, render_template, jsonify
import random

app = Flask(__name__)

# ==========================================
# 1. CLASSE MÃE (BASE)
# ==========================================
class Elevador:
    def __init__(self, tipo, peso_maximo, peso_unidade):
        self.tipo = tipo
        self.andar_atual = 1
        self.andar_minimo = 1
        self.total_andares = 15
        
        # Propriedades que mudam conforme o tipo (Polimorfismo)
        self.peso_maximo = peso_maximo  
        self.peso_unidade = peso_unidade # Peso de 1 pessoa ou 1 caixa de carga
        
        self.passageiros = 0 # Quantidade de itens/pessoas dentro
        self.peso_atual = 0     
        self.fila_chamados = [] 
        self.em_emergencia = False
        self.status = "Parado"  

    def adicionar_chamado(self, andar_destino):
        if self.em_emergencia:
            return False, "Elevador em Modo de Emergência!"
        
        if self.peso_atual > self.peso_maximo:
            return False, "Excesso de peso detectado!"

        if self.andar_minimo <= andar_destino <= self.total_andares:
            if andar_destino not in self.fila_chamados and andar_destino != self.andar_atual:
                self.fila_chamados.append(andar_destino)
                return True, f"Andar {andar_destino} adicionado à fila."
        
        return False, "Andar inválido ou já solicitado."

    def atualizar_posicao_final(self, andar_destino):
        if self.andar_minimo <= andar_destino <= self.total_andares:
            self.andar_atual = andar_destino
            
            if andar_destino in self.fila_chamados:
                self.fila_chamados.remove(andar_destino)
            
            # Desembarque parcial aleatório adaptado ao peso da unidade
            if self.passageiros > 0:
                quem_desce = random.randint(1, self.passageiros)
                self.passageiros -= quem_desce
                self.peso_atual -= (quem_desce * self.peso_unidade)
            
            self.status = "Parado"

    def entrar_pessoa(self):
        if self.em_emergencia or len(self.fila_chamados) > 0 or self.status != "Parado":
            return False, "Portas fechadas! O elevador está ocupado."
            
        self.passageiros += 1
        self.peso_atual += self.peso_unidade
        return True, "Item/Passageiro adicionado."

    def sair_pessoa(self):
        if self.em_emergencia or len(self.fila_chamados) > 0 or self.status != "Parado":
            return False, "Portas fechadas! O elevador está ocupado."

        if self.passageiros > 0:
            self.passageiros -= 1
            self.peso_atual -= self.peso_unidade
            return True, "Item/Passageiro removido."
        return False, "Elevador já está vazio."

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
# 2. SUBCLASSES (POLIMORFISMO APLICADO)
# ==========================================

class ElevadorResidencial(Elevador):
    def __init__(self):
        # Nome: Residencial, Peso Máx: 450kg, Peso por Pessoa: 70kg
        super().__init__(tipo="Residencial", peso_maximo=450, peso_unidade=70)


class ElevadorCarga(Elevador):
    def __init__(self):
        # Nome: Carga, Peso Máx: 2000kg, Peso por Volume/Pallet: 300kg
        super().__init__(tipo="Carga Pesada", peso_maximo=2000, peso_unidade=300)

    # POLIMORFISMO: O elevador de carga avisa que está operando de forma pesada/lenta
    def adicionar_chamado(self, andar_destino):
        sucesso, mensagem = super().adicionar_chamado(andar_destino)
        if sucesso:
            return True, f"[Alerta Carga] {mensagem} Movimento mais lento ativado por segurança."
        return sucesso, mensagem


# ==========================================
# 3. INSTÂNCIA DO ELEVADOR ATIVO
# ==========================================
# Alterne aqui para testar o polimorfismo! 
# As rotas do Flask abaixo funcionam igual para ambos, sem mudar uma linha de código.

elevador = ElevadorCarga()  # Mude para ElevadorResidencial() quando quiser testar o outro.


# ==========================================
# 4. ROTAS FLASK
# ==========================================

@app.route("/")
def inicio():
    return render_template("index.html", andar=elevador.andar_atual)

@app.route("/api/status")
def api_status():
    return jsonify({
        "tipo": elevador.tipo,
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