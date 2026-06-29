import json
import os

class MyDatabase:
    def __init__(self, filename="datos_server.json"):
        self.filename = filename
        if not os.path.exists(self.filename):
            with open(self.filename, 'w') as f:
                json.dump({}, f)

    def _read(self):
        with open(self.filename, 'r') as f:
            return json.load(f)

    def _write(self, data):
        with open(self.filename, 'w') as f:
            json.dump(data, f, indent=4)

    def guardar(self, llave, valor):
        data = self._read()
        data[llave] = valor
        self._write(data)
        return f"OK: Guardado {llave} = {valor}"

    def obtener(self, llave):
        data = self._read()
        return data.get(llave, "ERROR: Llave no encontrada")