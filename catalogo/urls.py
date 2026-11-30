from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("tienda/", views.lista_productos, name="lista_productos"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("boletas/", views.historial_boletas, name="historial_boletas"),
    path("producto/<int:producto_id>/", views.detalle_producto, name="detalle_producto"),
    path("carrito/", views.ver_carrito, name="ver_carrito"),
    path("carrito/agregar/<int:producto_id>/", views.agregar_al_carrito, name="agregar_al_carrito"),
    path(
        "carrito/actualizar/<int:producto_id>/",
        views.actualizar_cantidad_carrito,
        name="actualizar_cantidad_carrito",
    ),
    path(
        "carrito/quitar/<int:producto_id>/",
        views.quitar_del_carrito,
        name="quitar_del_carrito",
    ),
    path("carrito/finalizar/", views.finalizar_compra, name="finalizar_compra"),
    path("checkout/", views.checkout, name="checkout"),
    path("compra/confirmada/", views.confirmacion_compra, name="confirmacion_compra"),
    path(
        "cuenta/login/",
        auth_views.LoginView.as_view(
            template_name="catalogo/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("cuenta/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("cuenta/registro/", views.registrarse, name="registro"),
]
