import os
import sys
import time
import json
import secrets
import ctypes
from multiprocessing import Process, Value, cpu_count, Event, Manager, Array
from datetime import datetime

# --- MOTOR DE ALTA PERFORMANCE (JOIA DA MENTE) ---
try:
    from coincurve import PrivateKey
    BACKEND = "COINCURVE (C-BINDING)"
except ImportError:
    print("\n[ERRO CRÍTICO] VOCÊ PRECISA DA JOIA DO PODER (coincurve).")
    print("Instale agora: pip install coincurve")
    sys.exit()

try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    # Fallback se não tiver colorama
    class Fore: RED=GREEN=YELLOW=CYAN=MAGENTA=WHITE=RESET=""
    class Style: BRIGHT=DIM=NORMAL=""

# --- ARQUIVOS E CONSTANTES ---
FILE_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET_FILE = os.path.join(FILE_DIR, "alvos.txt")
FOUND_FILE = os.path.join(FILE_DIR, "thanos_snap.txt")
CHECKPOINT_FILE = os.path.join(FILE_DIR, "checkpoint.json")

# Limite do Universo Bitcoin (Secp256k1)
MAX_KEY_LIMIT = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

# --- GERENCIADOR DA MANOPLA (Carregamento de Alvos) ---
class InfinityGauntlet:
    def __init__(self):
        self.addresses = set()
        self.pubkeys = set()
    
    def load(self):
        if not os.path.exists(TARGET_FILE):
            print(f"{Fore.RED}[!] Arquivo {TARGET_FILE} não encontrado!")
            return False
        
        print(f"{Fore.MAGENTA}[*] Carregando as Joias do Infinito (Base de Dados)...")
        count_addr = 0
        count_pub = 0
        with open(TARGET_FILE, 'r') as f:
            for line in f:
                line = line.strip()
                if not line: continue
                # Detecção Automática: Endereço ou PubKey
                if line.startswith("1") or line.startswith("3") or line.startswith("bc1"):
                    self.addresses.add(line)
                    count_addr += 1
                else:
                    self.pubkeys.add(line)
                    count_pub += 1
        
        print(f"{Fore.GREEN}[+] Poder Carregado: {count_addr} Endereços | {count_pub} PubKeys")
        return True

# --- WORKER THANOS (Onde a mágica acontece) ---
def worker_thanos(start_base, multiplier, mode, target_addresses, target_pubkeys, counter, found_event, stop_on_find, found_list, lock, shared_key_display, core_id):
    """
    Worker Unificado e Otimizado.
    Não usa try/except dentro do loop quente para máxima velocidade.
    """
    import hashlib, base58
    
    # Pré-carregamento de funções para evitar lookup global
    sha256 = hashlib.sha256
    new_ripemd160 = lambda: hashlib.new('ripemd160')
    b58encode = base58.b58encode_check
    PREFIX = b'\x00'
    
    current = start_base
    offset_count = 0
    
    # Loop Infinito
    while True:
        if stop_on_find and found_event.is_set(): return

        # Modo Random gera número novo a cada ciclo
        if mode == "RANDOM":
            current = int.from_bytes(secrets.token_bytes(32), 'big')

        # Proteção contra Fim do Universo (Overflow) no modo Geométrico
        elif current > MAX_KEY_LIMIT:
            offset_count += 1
            current = start_base + (offset_count * 1000000)

        # 1. GERAÇÃO (Int -> Bytes -> PrivateKey)
        # to_bytes é muito rápido em Python 3.10+
        priv_bytes = current.to_bytes(32, 'big')
        
        # A coincurve pode falhar se o número for 0 ou >= N (muito raro com nossa lógica, mas possível no random)
        try:
            pk = PrivateKey(priv_bytes)
        except:
            if mode != "RANDOM": current = 1 # Reset seguro
            continue

        # 2. DERIVAÇÃO (PubKey Compressed)
        pub_comp_bytes = pk.public_key.format(compressed=True)
        
        # 3. VERIFICAÇÃO (PubKey Hex) - Ultra Rápida
        if target_pubkeys:
            pub_hex = pub_comp_bytes.hex()
            if pub_hex in target_pubkeys:
                save_snap(current, pub_hex, "PubKey", found_list, lock)
                if stop_on_find: found_event.set()

        # 4. VERIFICAÇÃO (Endereço) - Requer Hash
        if target_addresses:
            h160 = new_ripemd160()
            h160.update(sha256(pub_comp_bytes).digest())
            addr = b58encode(PREFIX + h160.digest()).decode()
            
            if addr in target_addresses:
                save_snap(current, addr, "Address", found_list, lock)
                if stop_on_find: found_event.set()

        # 5. MOVIMENTO (O Pulo)
        if mode == "GEOMETRIC":
            if multiplier > 1:
                current = current * multiplier
            else:
                current += 1
        elif mode == "LINEAR":
            current += multiplier # Multiplier aqui é o Stride Total
        
        # 6. ATUALIZAÇÃO VISUAL (Thread 0 Only)
        # Batch update para não travar o contador
        if current % 1000 == 0:
            with counter.get_lock(): counter.value += 1000
            
            if core_id == 0:
                # CORREÇÃO DO BUG VISUAL:
                # Formatamos o INT direto para HEX string (64 chars). Sem lixo de memória.
                hex_str = format(current, '064x')
                try:
                    # Escreve na memória compartilhada
                    shared_key_display.value = hex_str.encode('utf-8')
                except: pass

def save_snap(private_int, public_data, type_found, found_list, lock):
    # Formata a chave para Hex limpo
    priv_hex = format(private_int, '064x')
    
    with lock:
        if priv_hex in found_list: return
        found_list.append(priv_hex)
    
    # Gera WIF para exibição
    import hashlib, base58
    extended = bytes.fromhex("80" + priv_hex)
    first = hashlib.sha256(extended).digest()
    chk = hashlib.sha256(first).digest()[:4]
    wif = base58.b58encode(extended + chk).decode()

    # O ESTALO DE THANOS (Visualização de Sucesso)
    print(f"\n{Fore.MAGENTA}{Style.BRIGHT}" + "█"*70)
    print(f"       EU SOU INEVITÁVEL. (CHAVE ENCONTRADA)")
    print(f"{Fore.MAGENTA}{Style.BRIGHT}" + "█"*70)
    print(f"{Fore.WHITE}[*] TIPO: {type_found}")
    print(f"{Fore.WHITE}[*] ALVO: {Fore.CYAN}{public_data}")
    print(f"{Fore.WHITE}[*] HEX : {Fore.GREEN}{priv_hex}")
    print(f"{Fore.WHITE}[*] WIF : {Fore.YELLOW}{wif}")
    print(f"{Fore.WHITE}[*] DEC : {private_int}")
    print(f"{Fore.MAGENTA}" + "█"*70 + f"{Style.RESET_ALL}\n")

    # Salva no arquivo
    with open(FOUND_FILE, "a") as f:
        f.write(f"[{datetime.now()}] TYPE: {type_found} | ALVO: {public_data} | KEY: {priv_hex} | WIF: {wif}\n")

# --- SMART SEEDS (Matemática para não repetir Threads) ---
def get_infinity_stones(num_cores, multiplier):
    """
    Gera sementes iniciais para o modo Geométrico garantindo que
    Thread B nunca caia no caminho da Thread A.
    """
    bases = []
    candidate = 1
    while len(bases) < num_cores:
        is_redundant = False
        for b in bases:
            if candidate % b == 0:
                ratio = candidate // b
                temp = ratio
                while temp > 1 and temp % multiplier == 0:
                    temp //= multiplier
                if temp == 1:
                    is_redundant = True # É redundante (ex: 2 é redundante de 1 se mult=2)
                    break
        if not is_redundant:
            bases.append(candidate)
        candidate += 1
    return bases

# --- UTILITÁRIOS ---
def save_checkpoint(val):
    with open(CHECKPOINT_FILE, "w") as f:
        json.dump({"last": val, "time": str(datetime.now())}, f)

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        try:
            with open(CHECKPOINT_FILE, "r") as f: return int(json.load(f)["last"])
        except: pass
    return 1

# --- MENU PRINCIPAL (INTERFACE THANOS) ---
def main():
    os.system('cls' if os.name == 'nt' else 'clear')
    print(f"{Fore.MAGENTA}{Style.BRIGHT}")
    print(r"""
    ████████╗██╗  ██╗ █████╗ ███╗   ██╗ ██████╗ ███████╗
    ╚══██╔══╝██║  ██║██╔══██╗████╗  ██║██╔═══██╗██╔════╝
       ██║   ███████║███████║██╔██╗ ██║██║   ██║███████╗
       ██║   ██╔══██║██╔══██║██║╚██╗██║██║   ██║╚════██║
       ██║   ██║  ██║██║  ██║██║ ╚████║╚██████╔╝███████║
       ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝ ╚══════╝
                  ULTIMATE EDITION
    """)
    print(f"{Fore.WHITE}[*] Hardware: AMD Ryzen 5 2600 ({cpu_count()} Threads)")
    print(f"{Fore.WHITE}[*] Motor: {BACKEND}")
    print("-" * 70)

    # Memória Compartilhada
    manager = Manager()
    found_list = manager.list()
    lock = manager.Lock()
    
    # Array de visualização (66 chars = 64 hex + buffer)
    shared_key_display = Array('c', 66) 
    shared_key_display.value = b"Carregando a Manopla..."

    # Carregar Alvos
    gauntlet = InfinityGauntlet()
    if not gauntlet.load():
        with open(TARGET_FILE, 'w') as f: f.write("1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH\n")
        print(f"{Fore.YELLOW}[!] Arquivo de teste criado. Adicione seus alvos e reinicie.")
        return

    # Menu de Opções Completas
    print(f"\n{Fore.MAGENTA}[ESCOLHA SEU DESTINO]")
    print(f"{Fore.WHITE}1. {Fore.CYAN}Modo GEOMÉTRICO {Fore.WHITE}(Multiplicação Explosiva - Sua Tabela)")
    print(f"{Fore.WHITE}2. {Fore.CYAN}Modo SEQUENCIAL {Fore.WHITE}(Varredura Padrão)")
    print(f"{Fore.WHITE}3. {Fore.CYAN}Range Attack {Fore.WHITE}(Definir Bit Inicial)")
    print(f"{Fore.WHITE}4. {Fore.CYAN}Modo RANDOM {Fore.WHITE}(Loteria Pura)")
    
    choice = input(f"\n{Fore.GREEN}>> Opção: ")

    # Configuração Inicial
    start_num = 1
    mode = "LINEAR"
    multiplier = 1 

    if choice == "1":
        mode = "GEOMETRIC"
        print(f"\n{Fore.MAGENTA}[CONFIGURAÇÃO EXPONENCIAL]")
        print("Digite o fator da sua tabela (ex: 2, 10, 100...)")
        try: multiplier = int(input(f"{Fore.GREEN}>> Multiplicador: "))
        except: multiplier = 100
        if multiplier < 2: multiplier = 2

    elif choice == "3":
        mode = "LINEAR"
        print(f"\n{Fore.MAGENTA}[CONFIGURAÇÃO DE ALCANCE]")
        bit = input(f"{Fore.GREEN}>> Bit Inicial (Ex: 66): ")
        try: start_num = 2 ** (int(bit) - 1)
        except: start_num = 1
        stride_in = input(f"{Fore.GREEN}>> Pulo/Stride (Padrão 1): ")
        multiplier = int(stride_in) if stride_in else 1

    elif choice == "4":
        mode = "RANDOM"
    
    else: # Sequencial (Opção 2)
        mode = "LINEAR"
        cp = load_checkpoint()
        if cp > 1:
            if input(f"{Fore.YELLOW}[?] Retomar checkpoint {cp}? (s/n): ").lower() == 's':
                start_num = cp
        try:
            stride_in = input(f"{Fore.GREEN}>> Pulo/Stride (Padrão 1): ")
            multiplier = int(stride_in) if stride_in else 1
        except: multiplier = 1

    # Pergunta Final
    stop_on_find = input(f"\n{Fore.YELLOW}[?] Parar ao encontrar a primeira chave? (s/n): ").lower() == 's'

    num_cores = cpu_count()
    counter = Value('L', 0)
    found_event = Event()
    processes = []
    
    print(f"\n{Fore.MAGENTA}[*] Iniciando o Estalo... (Aperte CTRL+C para sair)")

    # Geração de Sementes (Onde cada thread começa)
    seeds = []
    if mode == "GEOMETRIC":
        # Usa algoritmo inteligente para evitar duplicatas
        seeds = get_infinity_stones(num_cores, multiplier)
    else:
        # Modo Linear/Range: Offset simples (Start, Start+1, Start+2...)
        for i in range(num_cores):
            seeds.append(start_num + (i * multiplier)) # Multiplier aqui é o Stride unitário se houver

    # Lançar Threads
    for i in range(num_cores):
        # Definição do Passo/Salto (Multiplier Real)
        real_multiplier = multiplier
        if mode == "LINEAR":
            # No modo linear, cada thread pula (TotalCores * StrideUnitario)
            real_multiplier = num_cores * multiplier
        
        # Cria o processo
        p = Process(target=worker_thanos, args=(
            seeds[i],           # Ponto de Partida Único
            real_multiplier,    # Passo (Soma ou Multiplicação)
            mode,               # Tipo de Lógica
            gauntlet.addresses, 
            gauntlet.pubkeys, 
            counter, 
            found_event, 
            stop_on_find, 
            found_list, 
            lock, 
            shared_key_display, # Array Visual
            i                   # ID do Core
        ))
        p.daemon = True
        p.start()
        processes.append(p)

    # Monitoramento em Tempo Real
    start_time = time.time()
    try:
        while True:
            # Se parar ao encontrar e já encontrou, sai
            if stop_on_find and found_event.is_set():
                time.sleep(1) # Aguarda prints finais
                break
            
            time.sleep(0.2) # Atualização visual fluida
            elapsed = time.time() - start_time
            total = counter.value
            
            # Leitura SEGURA da chave visual
            try:
                # Decodifica os bytes para string
                current_hex_view = shared_key_display.value.decode('utf-8')
            except:
                current_hex_view = "Sincronizando..."

            if elapsed > 0:
                hps = total / elapsed
                
                # Interface Thanos
                # \033[F move o cursor para cima para animar a mesma linha
                sys.stdout.write(
                    f"\r{Fore.MAGENTA}[THANOS] "
                    f"{Fore.WHITE}Speed: {Fore.GREEN}{hps:,.0f} k/s "
                    f"{Fore.WHITE}| Total: {total:,} "
                    f"{Fore.WHITE}| Modo: {Fore.CYAN}{mode} (x{multiplier})\n"
                    f"{Fore.YELLOW}>> KEY: {Fore.WHITE}{current_hex_view}\033[F"
                )
                sys.stdout.flush()
                
                # Checkpoint periódico (apenas Linear)
                if mode == "LINEAR" and int(elapsed) % 30 == 0:
                    current_dec = start_num + (total * multiplier)
                    save_checkpoint(current_dec)

    except KeyboardInterrupt:
        print(f"\n\n\n{Fore.RED}[!] O universo foi poupado... (Encerrando)")
        if mode == "LINEAR":
            save_checkpoint(start_num + (counter.value * multiplier))

    print(f"\n{Fore.WHITE}[*] Fim de Jogo.")

if __name__ == "__main__":
    main()