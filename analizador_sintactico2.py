import tkinter as tk
from tkinter import ttk, messagebox
import re
import sys
import io

# =============================================================================
# LÓGICA DEL COMPILADOR COMPLETO (Declaraciones, Asignaciones, Expresiones)
# =============================================================================

class Token:
    def __init__(self, tipo, valor):
        self.tipo  = tipo   
        self.valor = valor  

    def __repr__(self):
        return f"Token({self.tipo!r}, {self.valor!r})"

    def __str__(self):
        if self.tipo == self.valor:
            return self.tipo
        return f"{self.tipo}({self.valor})"


class AnalizadorLexico:
    OPERADORES = set('+-*/()=;')
    RESERVADAS = {'int', 'mostrar'}

    def __init__(self, texto: str):
        self.texto = texto
        self.pos   = 0

    def siguiente_token(self) -> Token:
        while self.pos < len(self.texto) and self.texto[self.pos].isspace():
            self.pos += 1

        if self.pos >= len(self.texto):
            return Token('$', '$')  

        ch = self.texto[self.pos]

        if ch.isdigit():
            inicio = self.pos
            while self.pos < len(self.texto) and self.texto[self.pos].isdigit():
                self.pos += 1
            lexema = self.texto[inicio:self.pos]
            return Token('num', lexema)

        if ch.isalpha() or ch == '_':
            inicio = self.pos
            while self.pos < len(self.texto) and (self.texto[self.pos].isalnum() or self.texto[self.pos] == '_'):
                self.pos += 1
            lexema = self.texto[inicio:self.pos]
            if lexema in self.RESERVADAS:
                return Token(lexema, lexema)
            return Token('id', lexema)

        if ch in self.OPERADORES:
            self.pos += 1
            return Token(ch, ch)

        raise SyntaxError(f"Carácter léxico no reconocido: '{ch}' en posición {self.pos}")

    def tokenizar(self) -> list:
        tokens = []
        while True:
            tok = self.siguiente_token()
            tokens.append(tok)
            if tok.tipo == '$':
                break
        return tokens


# --- Análisis Formal LL(1) Ampliado ---

class GramaticaLL1:
    EPSILON = 'ε'
    FIN = '$'

    def __init__(self):
        self.no_terminales = ["P", "S", "E", "E'", "T", "T'", "F"]
        self.terminales = ['int', 'id', '=', ';', 'mostrar', '+', '-', '*', '/', '(', ')', 'num', '$']
        # P = Programa, S = Sentencia, E = Expresion
        self.producciones = [
            ("P",   ["S", "P"]),                   # 0: Recursividad para múltiples líneas
            ("P",   [self.EPSILON]),               # 1: Fin del programa
            ("S",   ["int", "id", "=", "E", ";"]), # 2: Declaración
            ("S",   ["id", "=", "E", ";"]),        # 3: Asignación
            ("S",   ["mostrar", "E", ";"]),        # 4: Comando mostrar
            ("E",   ["T", "E'"]),                  # 5: Matemáticas base
            ("E'",  ["+", "T", "E'"]),             # 6
            ("E'",  ["-", "T", "E'"]),             # 7
            ("E'",  [self.EPSILON]),               # 8
            ("T",   ["F", "T'"]),                  # 9
            ("T'",  ["*", "F", "T'"]),             # 10
            ("T'",  ["/", "F", "T'"]),             # 11
            ("T'",  [self.EPSILON]),               # 12
            ("F",   ["(", "E", ")"]),              # 13
            ("F",   ["num"]),                      # 14
            ("F",   ["id"]),                       # 15
        ]
        self.simbolo_inicial = "P"
        self._primero = {}
        self._siguiente = {}
        self._calcular_primero()
        self._calcular_siguiente()

    def es_terminal(self, s: str) -> bool:
        return s not in self.no_terminales and s != self.EPSILON

    def _calcular_primero(self):
        for nt in self.no_terminales:
            self._primero[nt] = set()
        for t in self.terminales:
            self._primero[t] = {t}
        self._primero[self.EPSILON] = {self.EPSILON}

        cambio = True
        while cambio:
            cambio = False
            for (cab, cuerpo) in self.producciones:
                antes = len(self._primero[cab])
                nuevo = self._primero_de_cadena(cuerpo)
                self._primero[cab] |= nuevo
                if len(self._primero[cab]) > antes:
                    cambio = True

    def _primero_de_cadena(self, cadena: list) -> set:
        resultado = set()
        for simbolo in cadena:
            p = self._primero.get(simbolo, set())
            resultado |= (p - {self.EPSILON})
            if self.EPSILON not in p:
                break
        else:
            resultado.add(self.EPSILON)
        return resultado

    def _calcular_siguiente(self):
        for nt in self.no_terminales:
            self._siguiente[nt] = set()
        self._siguiente[self.simbolo_inicial].add('$')

        cambio = True
        while cambio:
            cambio = False
            for (cab, cuerpo) in self.producciones:
                for i, B in enumerate(cuerpo):
                    if B in self.no_terminales:
                        resto = cuerpo[i+1:]
                        antes = len(self._siguiente[B])
                        if resto:
                            p_resto = self._primero_de_cadena(resto)
                            self._siguiente[B] |= (p_resto - {self.EPSILON})
                            if self.EPSILON in p_resto:
                                self._siguiente[B] |= self._siguiente[cab]
                        else:
                            self._siguiente[B] |= self._siguiente[cab]
                        if len(self._siguiente[B]) > antes:
                            cambio = True

    def construir_tabla_ll1(self) -> dict:
        tabla = {}
        for i, (cab, cuerpo) in enumerate(self.producciones):
            prim = self._primero_de_cadena(cuerpo)
            for a in prim - {self.EPSILON}:
                key = (cab, a)
                tabla[key] = i
            if self.EPSILON in prim:
                for b in self._siguiente[cab]:
                    key = (cab, b)
                    if key not in tabla:
                        tabla[key] = i
        return tabla

    def mostrar_conjuntos(self):
        pass # Por brevedad, puedes añadir los prints del anterior aquí

    def mostrar_tabla_ll1(self, tabla):
        print("=" * 140)
        print("  TABLA DE ANÁLISIS LL(1)  M[A, a] (ACTUALIZADA PARA SENTENCIAS)")
        print("=" * 140)
        cols = self.terminales
        ancho = 10
        encabezado = f"  {'NT':<4}" + "".join(f"{c:^{ancho}}" for c in cols)
        print(encabezado)
        print("  " + "-" * (4 + len(cols)*ancho))
        for nt in self.no_terminales:
            fila = f"  {nt:<4}"
            for col in cols:
                key = (nt, col)
                if key in tabla:
                    cab, cuerpo = self.producciones[tabla[key]]
                    prod_str = f"{cab}→{''.join(cuerpo)}"
                    fila += f"{prod_str:^{ancho}}"
                else:
                    fila += f"{'':^{ancho}}"
            print(fila)
        print()


class AnalizadorLL1:
    def __init__(self, gramatica: GramaticaLL1, tabla: dict):
        self.gram  = gramatica
        self.tabla = tabla

    def analizar(self, tokens: list) -> bool:
        pila = ['$', self.gram.simbolo_inicial]
        cursor = 0
        print("=" * 100)
        print("  ANÁLISIS LL(1) — PREDICTIVO NO RECURSIVO")
        print("=" * 100)
        while True:
            if cursor >= len(tokens): break
            tope   = pila[-1]
            actual = tokens[cursor]
            if tope == '$' and actual.tipo == '$':
                print("  ACEPTAR ✓")
                return True
            elif tope == '$' and actual.tipo != '$':
                return False
            elif self.gram.es_terminal(tope) or tope == '$':
                if tope == actual.tipo:
                    pila.pop()
                    cursor += 1
                else:
                    return False
            else:
                key = (tope, actual.tipo)
                if key in self.tabla:
                    idx = self.tabla[key]
                    cab, cuerpo = self.gram.producciones[idx]
                    pila.pop()
                    if cuerpo != [self.gram.EPSILON]:
                        for s in reversed(cuerpo):
                            pila.append(s)
                    print(f"  Producción {cab} → {' '.join(cuerpo)}")
                else:
                    return False
        return False


# --- Árbol Sintáctico ---

class NodoAST:
    def __init__(self, tipo, valor=None, hijos=None):
        self.tipo   = tipo
        self.valor  = valor
        self.hijos  = hijos or []

    def imprimir(self, prefijo="", es_ultimo=True):
        conector = "└── " if es_ultimo else "├── "
        label    = f"{self.tipo}" + (f" [{self.valor}]" if self.valor else "")
        print(prefijo + conector + label)
        extension = "    " if es_ultimo else "│   "
        for i, hijo in enumerate(self.hijos):
            hijo.imprimir(prefijo + extension, i == len(self.hijos) - 1)


class AnalizadorDescendenteRecursivo:
    def __init__(self, tokens: list):
        self.tokens  = tokens
        self.cursor  = 0
        self.errores = []

    @property
    def actual(self) -> Token:
        if self.cursor < len(self.tokens):
            return self.tokens[self.cursor]
        return Token('$', '$')

    def coincidir(self, tipo_esperado: str) -> Token:
        tok = self.actual
        if tok.tipo == tipo_esperado:
            self.cursor += 1
            return tok
        else:
            msg = f"Error Sintáctico (Posición {self.cursor}): Se esperaba '{tipo_esperado}', llegó '{tok.tipo}'"
            self.errores.append(msg)
            raise SyntaxError(msg)

    def analizar(self) -> NodoAST:
        try:
            arbol = self._P()
            self.coincidir('$')
            return arbol
        except SyntaxError:
            return None

    def _P(self) -> NodoAST:
        nodo = NodoAST("Programa")
        # Mientras haya sentencias (empiezan por int, id o mostrar)
        while self.actual.tipo in ['int', 'id', 'mostrar']:
            nodo.hijos.append(self._S())
        return nodo

    def _S(self) -> NodoAST:
        # Declaración: int id = E ;
        if self.actual.tipo == 'int':
            self.coincidir('int')
            t_id = self.coincidir('id')
            self.coincidir('=')
            expr = self._E()
            self.coincidir(';')
            return NodoAST("Declaracion", hijos=[NodoAST("id", t_id.valor), expr])
        
        # Asignación: id = E ;
        elif self.actual.tipo == 'id':
            t_id = self.coincidir('id')
            self.coincidir('=')
            expr = self._E()
            self.coincidir(';')
            return NodoAST("Asignacion", hijos=[NodoAST("id", t_id.valor), expr])
        
        # Mostrar: mostrar E ;
        elif self.actual.tipo == 'mostrar':
            self.coincidir('mostrar')
            expr = self._E()
            self.coincidir(';')
            return NodoAST("Mostrar", hijos=[expr])
        else:
            raise SyntaxError(f"Instrucción inválida '{self.actual.tipo}'")

    def _E(self) -> NodoAST:
        nodo = NodoAST("E")
        nodo.hijos.append(self._T())
        nodo.hijos.append(self._Ep())
        return nodo

    def _Ep(self) -> NodoAST:
        nodo = NodoAST("E'")
        tok = self.actual.tipo
        if tok == '+':
            nodo.hijos.append(NodoAST("+", "+"))
            self.coincidir('+')
            nodo.hijos.append(self._T())
            nodo.hijos.append(self._Ep())
        elif tok == '-':
            nodo.hijos.append(NodoAST("-", "-"))
            self.coincidir('-')
            nodo.hijos.append(self._T())
            nodo.hijos.append(self._Ep())
        else:
            nodo.hijos.append(NodoAST("ε"))
        return nodo

    def _T(self) -> NodoAST:
        nodo = NodoAST("T")
        nodo.hijos.append(self._F())
        nodo.hijos.append(self._Tp())
        return nodo

    def _Tp(self) -> NodoAST:
        nodo = NodoAST("T'")
        tok = self.actual.tipo
        if tok == '*':
            nodo.hijos.append(NodoAST("*", "*"))
            self.coincidir('*')
            nodo.hijos.append(self._F())
            nodo.hijos.append(self._Tp())
        elif tok == '/':
            nodo.hijos.append(NodoAST("/", "/"))
            self.coincidir('/')
            nodo.hijos.append(self._F())
            nodo.hijos.append(self._Tp())
        else:
            nodo.hijos.append(NodoAST("ε"))
        return nodo

    def _F(self) -> NodoAST:
        nodo = NodoAST("F")
        tok  = self.actual.tipo
        if tok == '(':
            self.coincidir('(')
            nodo.hijos.append(NodoAST("(", "("))
            nodo.hijos.append(self._E())
            self.coincidir(')')
            nodo.hijos.append(NodoAST(")", ")"))
        elif tok == 'num':
            t = self.coincidir('num')
            nodo.hijos.append(NodoAST("num", t.valor))
        elif tok == 'id':
            t = self.coincidir('id')
            nodo.hijos.append(NodoAST("id", t.valor))
        else:
            msg = f"Se esperaba '(', 'num' o 'id', llegó '{tok}'"
            self.errores.append(msg)
            raise SyntaxError(msg)
        return nodo

# =============================================================================
# --- ANÁLISIS SEMÁNTICO (Tabla de Símbolos Real Dinámica) ---
# =============================================================================

class AnalizadorSemantico:
    def __init__(self):
        self.tabla_simbolos = set() # Nace vacía, se llena con el código
        self.errores = []

    def analizar(self, arbol: NodoAST) -> list:
        self.errores.clear()
        self.tabla_simbolos.clear()
        self._recorrer(arbol)
        return self.errores

    def _recorrer(self, nodo: NodoAST):
        if nodo is None: return

        if nodo.tipo == "Declaracion":
            nombre_var = nodo.hijos[0].valor
            if nombre_var in self.tabla_simbolos:
                self.errores.append(f"Semántica: La variable '{nombre_var}' ya ha sido declarada.")
            else:
                self.tabla_simbolos.add(nombre_var)
            self._recorrer(nodo.hijos[1]) # Revisa la expresión asignada
            return
            
        if nodo.tipo == "Asignacion":
            nombre_var = nodo.hijos[0].valor
            if nombre_var not in self.tabla_simbolos:
                self.errores.append(f"Semántica: No puedes asignar a '{nombre_var}'. Debes declararla con 'int' primero.")
            self._recorrer(nodo.hijos[1])
            return

        if nodo.tipo == "id":
            if nodo.valor not in self.tabla_simbolos:
                self.errores.append(f"Semántica: Estás usando la variable '{nodo.valor}' que no existe.")

        # Prevención de División por cero
        if nodo.tipo == "T'" and len(nodo.hijos) >= 2:
            op = nodo.hijos[0]
            if op.tipo == "/":
                hijo_f = nodo.hijos[1]
                if len(hijo_f.hijos) > 0 and hijo_f.hijos[0].tipo == "num":
                    if float(hijo_f.hijos[0].valor) == 0:
                        self.errores.append("Semántica: Fatal, División por cero detectada.")

        for hijo in nodo.hijos:
            self._recorrer(hijo)


# =============================================================================
# --- EJECUCIÓN DEL CÓDIGO (Runtime) ---
# =============================================================================

class EvaluadorAST:
    def __init__(self):
        self.vars = {}
        self.salida = []

    def evaluar(self, nodo: NodoAST):
        if nodo is None: return None
        
        if nodo.tipo == "Programa":
            for hijo in nodo.hijos:
                self.evaluar(hijo)
            return self.salida
            
        if nodo.tipo in ["Declaracion", "Asignacion"]:
            nombre_var = nodo.hijos[0].valor
            valor = self._eval_expr(nodo.hijos[1])
            self.vars[nombre_var] = valor
            
        if nodo.tipo == "Mostrar":
            valor = self._eval_expr(nodo.hijos[0])
            self.salida.append(valor)

    def _eval_expr(self, nodo: NodoAST):
        if nodo is None: return None
        if nodo.tipo == "E":
            t  = self._eval_expr(nodo.hijos[0])
            ep = self._eval_expr(nodo.hijos[1])
            return t if ep is None else t + ep
        if nodo.tipo == "E'":
            if not nodo.hijos or nodo.hijos[0].tipo == "ε": return None
            op  = nodo.hijos[0].tipo
            t   = self._eval_expr(nodo.hijos[1])
            ep  = self._eval_expr(nodo.hijos[2])
            val = t if ep is None else t + ep
            return val if op == '+' else -val
        if nodo.tipo == "T":
            f  = self._eval_expr(nodo.hijos[0])
            tp = self._eval_expr(nodo.hijos[1])
            return f if tp is None else f * tp
        if nodo.tipo == "T'":
            if not nodo.hijos or nodo.hijos[0].tipo == "ε": return None
            op  = nodo.hijos[0].tipo
            f   = self._eval_expr(nodo.hijos[1])
            tp  = self._eval_expr(nodo.hijos[2])
            val = f if tp is None else f * tp
            return val if op == '*' else 1/val
        if nodo.tipo == "F":
            h = nodo.hijos[0]
            if h.tipo == "(": return self._eval_expr(nodo.hijos[1])
            if h.tipo == "num": return float(h.valor)
            if h.tipo == "id": return float(self.vars.get(h.valor, 0.0)) 
        return None

# =============================================================================
# INTERFAZ GRÁFICA (UI)
# =============================================================================

def analizar_codigo():
    codigo = text_area.get("1.0", tk.END).strip()
    if not codigo: return

    for row in tabla.get_children(): tabla.delete(row)
    
    for txt in [txt_ast, txt_ll1, txt_sem]:
        txt.config(state=tk.NORMAL)
        txt.delete("1.0", tk.END)

    try:
        # 1. Léxico
        lexico = AnalizadorLexico(codigo)
        tokens = lexico.tokenizar()
        for t in tokens:
            if t.tipo != '$': tabla.insert("", tk.END, values=(t.tipo, t.valor))

        # 2. Sintáctico (AST)
        desc = AnalizadorDescendenteRecursivo(tokens) 
        arbol = desc.analizar()

        if arbol:
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            arbol.imprimir()
            ast_str = sys.stdout.getvalue()
            sys.stdout = old_stdout

            txt_ast.insert(tk.END, "Árbol Sintáctico Abstracto (AST):\n\n")
            txt_ast.insert(tk.END, ast_str)
            
            # 4. Semántico
            semantico = AnalizadorSemantico()
            errores_sem = semantico.analizar(arbol)
            
            txt_sem.insert(tk.END, "=== ANÁLISIS SEMÁNTICO ===\n\n")
            if errores_sem:
                txt_sem.insert(tk.END, "Errores detectados:\n\n")
                for err in errores_sem: txt_sem.insert(tk.END, " ❌ " + err + "\n")
                txt_ast.insert(tk.END, "\n=> Ejecución bloqueada por Errores Semánticos.\n")
            else:
                txt_sem.insert(tk.END, " ✅ Semántica correcta.\nTodas las variables están bien declaradas.\n")

                # Ejecución Real (Output)
                evaluador = EvaluadorAST()
                salida = evaluador.evaluar(arbol)
                if salida is not None:
                    txt_ast.insert(tk.END, "\n" + "="*30 + "\n=> CONSOLA DE SALIDA:\n" + "="*30 + "\n")
                    for val in salida:
                        txt_ast.insert(tk.END, f" > {val}\n")
        else:
            txt_ast.insert(tk.END, "Error Sintáctico detectado:\n")
            for err in desc.errores: txt_ast.insert(tk.END, err + "\n")
            txt_sem.insert(tk.END, "El análisis semántico no se ejecutó debido a errores de sintaxis.\n")

        # 3. Formal LL(1)
        gramatica = GramaticaLL1()
        tabla_ll1 = gramatica.construir_tabla_ll1()
        analizador_ll = AnalizadorLL1(gramatica, tabla_ll1)

        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        gramatica.mostrar_tabla_ll1(tabla_ll1)
        lexico_ll1 = AnalizadorLexico(codigo)
        analizador_ll.analizar(lexico_ll1.tokenizar())
        ll1_str = sys.stdout.getvalue()
        sys.stdout = old_stdout

        txt_ll1.insert(tk.END, ll1_str)

    except Exception as e:
        messagebox.showerror("Error", str(e))

    for txt in [txt_ast, txt_ll1, txt_sem]: txt.config(state=tk.DISABLED)

# --- UI Setup ---
root = tk.Tk()
root.title("Compilador Python Completo - Ejecución Dinámica")
root.geometry("850x700")
root.configure(padx=20, pady=20)

lbl_titulo = tk.Label(root, text="Escribe tu programa:", font=("Arial", 12, "bold"))
lbl_titulo.pack(anchor="w", pady=(0, 5))

# CÓDIGO DE PRUEBA PRECARGADO
codigo_prueba = """int salario = 3000 ;
int bono = 500 ;
salario = salario + bono ;
mostrar salario ;"""

text_area = tk.Text(root, height=6, width=70, font=("Consolas", 12))
text_area.insert("1.0", codigo_prueba)
text_area.pack(fill="x", pady=(0, 10))

btn_analizar = tk.Button(root, text="Compilar y Ejecutar", command=analizar_codigo, bg="#4CAF50", fg="white", font=("Arial", 11, "bold"))
btn_analizar.pack(pady=10)

notebook = ttk.Notebook(root)

frame_lexico = ttk.Frame(notebook)
tabla = ttk.Treeview(frame_lexico, columns=("Tipo", "Lexema"), show="headings", height=12)
tabla.heading("Tipo", text="Tipo")
tabla.heading("Lexema", text="Lexema")
tabla.pack(fill="both", expand=True, padx=5, pady=5)

frame_sintactico = ttk.Frame(notebook)
txt_ast = tk.Text(frame_sintactico, font=("Consolas", 10), state=tk.DISABLED, bg="#f4f4f4")
txt_ast.pack(fill="both", expand=True, padx=5, pady=5)

frame_ll1 = ttk.Frame(notebook)
scrollbar_ll1 = ttk.Scrollbar(frame_ll1)
scrollbar_ll1.pack(side=tk.RIGHT, fill=tk.Y)
txt_ll1 = tk.Text(frame_ll1, font=("Consolas", 9), state=tk.DISABLED, bg="#1e1e1e", fg="#00ff00", yscrollcommand=scrollbar_ll1.set) 
txt_ll1.pack(fill="both", expand=True, padx=5, pady=5)
scrollbar_ll1.config(command=txt_ll1.yview)

frame_semantico = ttk.Frame(notebook)
txt_sem = tk.Text(frame_semantico, font=("Consolas", 11), state=tk.DISABLED, bg="#ffffff")
txt_sem.pack(fill="both", expand=True, padx=5, pady=5)

notebook.add(frame_lexico, text="1. Léxico")
notebook.add(frame_sintactico, text="2. Sintáctico / Consola")
notebook.add(frame_ll1, text="3. Validación LL(1)")
notebook.add(frame_semantico, text="4. Análisis Semántico")

notebook.pack(fill="both", expand=True)

root.mainloop()