import unicodedata

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import RegistroPersonalizadoForm
from .models import Producto


CATEGORIAS = {
    "carpinteria": ("Carpintería", ("Carpinteria", "Carpintería")),
    "construccion": ("Construcción", ("Construccion", "Construcción")),
    "pintura": ("Pintura", ("Pintura",)),
    "gasfiteria": ("Gasfitería", ("Gasfiteria", "Gasfitería")),
    "electricidad": ("Electricidad", ("Electricidad",)),
}


def normalizar_categoria(categoria):
    return "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", categoria.casefold())
        if unicodedata.category(caracter) != "Mn"
    )


def tiene_acceso(request):
    return request.user.is_authenticated or request.session.get("es_invitado", False)


def home(request):
    productos_oferta = Producto.objects.filter(
        Q(nombre__icontains="martillo") | Q(nombre__icontains="cemento"),
        stock__gt=0,
    ).order_by("id")[:2]
    ofertas = [
        {
            "producto": producto,
            "precio_anterior": producto.precio,
            "precio_oferta": (producto.precio * 85 + 50) // 100,
        }
        for producto in productos_oferta
    ]
    return render(request, "catalogo/home.html", {"ofertas": ofertas})


def lista_productos(request):
    query = request.GET.get("q", "")
    categoria_solicitada = request.GET.get("categoria", "")
    categoria = CATEGORIAS.get(normalizar_categoria(categoria_solicitada))
    categoria_actual = categoria[0] if categoria else categoria_solicitada
    productos = Producto.objects.filter(nombre__icontains=query) if query else Producto.objects.all()
    if categoria_actual:
        if categoria:
            filtro_categoria = Q()
            for nombre_categoria in categoria[1]:
                filtro_categoria |= Q(categoria__iexact=nombre_categoria)
            productos = productos.filter(filtro_categoria)
        else:
            productos = productos.filter(categoria__iexact=categoria_actual)
    resumen = {
        "total": productos.count(),
        "disponibles": productos.filter(stock__gt=0).count(),
    }

    return render(
        request,
        "catalogo/lista.html",
        {
            "productos": productos,
            "resumen": resumen,
            "query": query,
            "categoria_actual": categoria_actual,
        },
    )


def dashboard(request):
    if not tiene_acceso(request):
        return redirect("login")
    return render(request, "catalogo/dashboard.html")


def detalle_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    return render(request, "catalogo/detalle.html", {"producto": producto})


def ver_carrito(request):
    carrito = request.session.get("carrito", {})
    items = []
    total_general = 0

    for prod_id, cantidad in carrito.items():
        try:
            producto = Producto.objects.get(id=int(prod_id))
        except Producto.DoesNotExist:
            continue
        subtotal = producto.precio * int(cantidad)
        total_general += subtotal
        items.append({"producto": producto, "cantidad": int(cantidad), "subtotal": subtotal})

    return render(request, "catalogo/carrito.html", {"items": items, "total": total_general})


def agregar_al_carrito(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    carrito = request.session.get("carrito", {})
    prod_id = str(producto_id)
    try:
        cantidad = int(request.POST.get("cantidad", 1)) if request.method == "POST" else 1
    except (TypeError, ValueError):
        messages.error(request, "Ingresa una cantidad válida.")
        return redirect("ver_carrito")

    if cantidad <= 0:
        carrito.pop(prod_id, None)
        request.session["carrito"] = carrito
        messages.success(request, f"Se eliminó {producto.nombre} del carrito.")
    else:
        nueva_cantidad = int(carrito.get(prod_id, 0)) + cantidad
        if nueva_cantidad > producto.stock:
            messages.error(request, f"Stock insuficiente para {producto.nombre}.")
        else:
            carrito[prod_id] = nueva_cantidad
            request.session["carrito"] = carrito
            messages.success(request, f"Se agregó {cantidad} de {producto.nombre} al carrito.")

    return redirect("ver_carrito")


@require_POST
def actualizar_cantidad_carrito(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    carrito = request.session.get("carrito", {})
    prod_id = str(producto_id)

    try:
        cantidad = int(request.POST.get("cantidad", ""))
    except (TypeError, ValueError):
        messages.error(request, "Ingresa una cantidad válida.")
        return redirect("ver_carrito")

    if cantidad <= 0:
        carrito.pop(prod_id, None)
        messages.success(request, f"Se eliminó {producto.nombre} del carrito.")
    elif cantidad > producto.stock:
        messages.error(request, f"Stock insuficiente para {producto.nombre}.")
        return redirect("ver_carrito")
    else:
        carrito[prod_id] = cantidad
        messages.success(request, f"Se actualizó la cantidad de {producto.nombre}.")

    request.session["carrito"] = carrito
    return redirect("ver_carrito")


@require_POST
def quitar_del_carrito(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    carrito = request.session.get("carrito", {})
    carrito.pop(str(producto_id), None)
    request.session["carrito"] = carrito
    messages.success(request, f"Se eliminó {producto.nombre} del carrito.")
    return redirect("ver_carrito")


@login_required(login_url="login")
def checkout(request):
    carrito = request.session.get("carrito", {})
    if not carrito:
        messages.error(request, "Tu carrito está vacío.")
        return redirect("ver_carrito")

    items = []
    total_general = 0
    for prod_id, cantidad in carrito.items():
        try:
            producto = Producto.objects.get(id=int(prod_id))
            cantidad = int(cantidad)
        except (TypeError, ValueError, Producto.DoesNotExist):
            messages.error(request, "Hay un producto con datos inválidos en el carrito.")
            return redirect("ver_carrito")

        if cantidad <= 0:
            messages.error(request, f"La cantidad solicitada para {producto.nombre} no es válida.")
            return redirect("ver_carrito")

        subtotal = producto.precio * cantidad
        total_general += subtotal
        items.append({"producto": producto, "cantidad": cantidad, "subtotal": subtotal})

    if request.method == "POST":
        numero_tarjeta = request.POST.get("numero_tarjeta", "").strip()
        pin = request.POST.get("pin", "").strip()

        if not numero_tarjeta.isdigit() or len(numero_tarjeta) < 12 or len(numero_tarjeta) > 19:
            messages.error(request, "Ingresa un número de tarjeta válido.")
            return render(request, "catalogo/checkout.html", {"items": items, "total": total_general})

        if not pin.isdigit() or len(pin) != 4:
            messages.error(request, "La clave secreta debe tener exactamente 4 dígitos numéricos.")
            return render(request, "catalogo/checkout.html", {"items": items, "total": total_general})

        try:
            with transaction.atomic():
                for item in items:
                    producto = Producto.objects.select_for_update().get(id=item["producto"].id)
                    if item["cantidad"] > producto.stock:
                        raise ValueError(f"Stock insuficiente para {producto.nombre}. Disponible: {producto.stock}.")
                    producto.stock -= item["cantidad"]
                    producto.save()

            request.session["carrito"] = {}
            request.session.modified = True
            messages.success(request, "Pago confirmado. Tu compra fue realizada con éxito.")
            return redirect("confirmacion_compra")
        except ValueError as exc:
            messages.error(request, str(exc))
            return render(request, "catalogo/checkout.html", {"items": items, "total": total_general})
        except Exception:
            messages.error(request, "No se pudo procesar el pago. Inténtalo nuevamente.")
            return render(request, "catalogo/checkout.html", {"items": items, "total": total_general})

    return render(request, "catalogo/checkout.html", {"items": items, "total": total_general})


@login_required(login_url="login")
def finalizar_compra(request):
    return redirect("checkout")


def confirmacion_compra(request):
    return render(request, "catalogo/confirmacion_compra.html")


def historial_boletas(request):
    if not tiene_acceso(request):
        return redirect("login")
    return render(request, "catalogo/historial_boletas.html")


def registrarse(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegistroPersonalizadoForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            return redirect("dashboard")
    else:
        form = RegistroPersonalizadoForm()

    return render(request, "catalogo/registro.html", {"form": form})


registro = registrarse
