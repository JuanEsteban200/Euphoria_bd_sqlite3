from locust import HttpUser, task, between

class EuphoriaUser(HttpUser):
    wait_time = between(0.1, 0.5)  # Espera mínima entre requests
    host = "https://euphoria.artisandev.site"

    @task(3)
    def ver_tienda(self):
        self.client.get("/")

    @task(2)
    def ver_productos(self):
        self.client.get("/productos/")

    @task(1)
    def ver_carrito(self):
        self.client.get("/carrito/")

    @task(1)
    def ver_checkout(self):
        self.client.get("/carrito/checkout/")