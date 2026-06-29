import hashlib

password = "Tics2026"

hash_maestro = hashlib.sha256(password.encode()).hexdigest()
print(f"Tu hash es: {hash_maestro}")