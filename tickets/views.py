from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db.models import Count, ProtectedError
from django.forms import Form
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import (CategoriaFallaForm, SolicitanteForm, TecnicoForm,
                    TicketSoporteForm)
from .models import CategoriaFalla, Solicitante, Tecnico, TicketSoporte


# ---------------------------------------------------------------
# Panel resumen
# ---------------------------------------------------------------
@login_required
def panel(request):
    conteo = {fila['estado']: fila['total']
              for fila in TicketSoporte.objects.values('estado').annotate(total=Count('id'))}
    # Un diccionario por estado para mostrarlo en tarjetas (incluye los que tienen 0)
    estados = [
        {'codigo': codigo, 'nombre': nombre, 'total': conteo.get(codigo, 0)}
        for codigo, nombre in TicketSoporte.ESTADOS
    ]
    contexto = {
        'estados': estados,
        'total': TicketSoporte.objects.count(),
        'ultimos': TicketSoporte.objects.select_related('categoria', 'tecnico')[:5],
        'sin_tecnico': TicketSoporte.objects.filter(tecnico__isnull=True)
                                            .exclude(estado='CERRADO').count(),
    }
    return render(request, 'tickets/panel.html', contexto)


# ---------------------------------------------------------------
# CRUD de tickets (vistas basadas en funciones)
# ---------------------------------------------------------------
@login_required
def ticket_lista(request):
    tickets = TicketSoporte.objects.select_related('categoria', 'solicitante', 'tecnico')

    estado = request.GET.get('estado', '')
    prioridad = request.GET.get('prioridad', '')
    if estado:
        tickets = tickets.filter(estado=estado)
    if prioridad:
        tickets = tickets.filter(prioridad=prioridad)

    contexto = {
        'tickets': tickets,
        'estados': TicketSoporte.ESTADOS,
        'prioridades': TicketSoporte.PRIORIDADES,
        'estado_sel': estado,
        'prioridad_sel': prioridad,
    }
    return render(request, 'tickets/ticket_lista.html', contexto)


@login_required
def ticket_detalle(request, pk):
    ticket = get_object_or_404(TicketSoporte, pk=pk)
    return render(request, 'tickets/ticket_detalle.html', {'ticket': ticket})


@login_required
def ticket_crear(request):
    if request.method == 'POST':
        form = TicketSoporteForm(request.POST)
        if form.is_valid():
            ticket = form.save()
            messages.success(request, f'Ticket #{ticket.pk} creado correctamente.')
            return redirect('ticket_detalle', pk=ticket.pk)
    else:
        form = TicketSoporteForm()
    return render(request, 'tickets/ticket_form.html', {'form': form, 'titulo': 'Nuevo ticket'})


@login_required
def ticket_editar(request, pk):
    ticket = get_object_or_404(TicketSoporte, pk=pk)
    if request.method == 'POST':
        form = TicketSoporteForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ticket actualizado correctamente.')
            return redirect('ticket_detalle', pk=ticket.pk)
    else:
        form = TicketSoporteForm(instance=ticket)
    return render(request, 'tickets/ticket_form.html',
                  {'form': form, 'titulo': f'Editar ticket #{ticket.pk}'})


@login_required
def ticket_eliminar(request, pk):
    ticket = get_object_or_404(TicketSoporte, pk=pk)
    if request.method == 'POST':
        ticket.delete()
        messages.success(request, 'Ticket eliminado.')
        return redirect('ticket_lista')
    return render(request, 'tickets/confirmar_eliminar.html',
                  {'objeto': ticket, 'volver': 'ticket_lista'})


@login_required
def ticket_cambiar_estado(request, pk):
    """Cambia el estado desde el detalle (botones rápidos). Solo acepta POST."""
    ticket = get_object_or_404(TicketSoporte, pk=pk)
    if request.method == 'POST':
        nuevo_estado = request.POST.get('estado')
        if nuevo_estado in dict(TicketSoporte.ESTADOS):
            ticket.estado = nuevo_estado
            # Al cerrar ponemos la fecha de hoy; al reabrir la quitamos
            if nuevo_estado == 'CERRADO' and not ticket.fecha_cierre:
                from django.utils import timezone
                ticket.fecha_cierre = timezone.localdate()
            elif nuevo_estado != 'CERRADO':
                ticket.fecha_cierre = None
            try:
                ticket.full_clean()   # aplica las reglas de negocio del modelo
                ticket.save()
                messages.success(request, f'Estado cambiado a {ticket.get_estado_display()}.')
            except ValidationError as error:
                for mensajes in error.message_dict.values():
                    for mensaje in mensajes:
                        messages.error(request, mensaje)
    return redirect('ticket_detalle', pk=ticket.pk)


# ---------------------------------------------------------------
# CRUD de catálogos (vistas basadas en clases)
# Las tres comparten la misma estructura y las mismas plantillas.
# ---------------------------------------------------------------
class CatalogoMixin(LoginRequiredMixin):
    """Datos que cambian entre catálogos: modelo, formulario, nombres de URL y textos."""
    template_name = 'tickets/catalogo_form.html'
    nombre_plural = ''
    nombre_singular = ''
    url_base = ''   # prefijo de las URLs: categoria, tecnico, solicitante

    def get_success_url(self):
        return reverse_lazy(f'{self.url_base}_lista')

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['nombre_plural'] = self.nombre_plural
        contexto['nombre_singular'] = self.nombre_singular
        contexto['url_base'] = self.url_base
        return contexto


class CatalogoLista(CatalogoMixin, ListView):
    template_name = 'tickets/catalogo_lista.html'
    context_object_name = 'objetos'
    campos = []   # nombres de los campos que se muestran como columnas

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        modelo = self.model
        contexto['columnas'] = [modelo._meta.get_field(c).verbose_name.capitalize() for c in self.campos]
        # Cada fila: (objeto, [valores de las columnas])
        contexto['filas'] = [
            (obj, [getattr(obj, c) for c in self.campos]) for obj in contexto['objetos']
        ]
        return contexto


class CatalogoCrear(CatalogoMixin, CreateView):
    def form_valid(self, form):
        messages.success(self.request, f'{self.nombre_singular} creado correctamente.')
        return super().form_valid(form)


class CatalogoEditar(CatalogoMixin, UpdateView):
    def form_valid(self, form):
        messages.success(self.request, f'{self.nombre_singular} actualizado correctamente.')
        return super().form_valid(form)


class CatalogoEliminar(CatalogoMixin, DeleteView):
    template_name = 'tickets/catalogo_eliminar.html'

    # Eliminar no necesita campos. Sin esto, DeleteView usaba el formulario del
    # catalogo (form_class), que exige datos y siempre fallaba: la pagina se
    # recargaba y nunca se borraba nada.
    def get_form_class(self):
        return Form

    def post(self, request, *args, **kwargs):
        # Si tiene tickets asociados, PROTECT impide borrarlo: avisamos en vez de fallar
        try:
            respuesta = super().post(request, *args, **kwargs)
            messages.success(request, f'{self.nombre_singular} eliminado.')
            return respuesta
        except ProtectedError:
            messages.error(request, 'No se puede eliminar: tiene tickets asociados.')
            return redirect(self.get_success_url())


# --- Categorías de falla ---
class CategoriaMixin:
    model = CategoriaFalla
    form_class = CategoriaFallaForm
    nombre_plural = 'Categorías de falla'
    nombre_singular = 'Categoría'
    url_base = 'categoria'


class CategoriaLista(CategoriaMixin, CatalogoLista):
    campos = ['nombre', 'descripcion']


class CategoriaCrear(CategoriaMixin, CatalogoCrear): pass
class CategoriaEditar(CategoriaMixin, CatalogoEditar): pass
class CategoriaEliminar(CategoriaMixin, CatalogoEliminar): pass


# --- Técnicos ---
class TecnicoMixin:
    model = Tecnico
    form_class = TecnicoForm
    nombre_plural = 'Técnicos'
    nombre_singular = 'Técnico'
    url_base = 'tecnico'


class TecnicoLista(TecnicoMixin, CatalogoLista):
    campos = ['nombre', 'email', 'especialidad', 'activo']


class TecnicoCrear(TecnicoMixin, CatalogoCrear): pass
class TecnicoEditar(TecnicoMixin, CatalogoEditar): pass
class TecnicoEliminar(TecnicoMixin, CatalogoEliminar): pass


# --- Solicitantes ---
class SolicitanteMixin:
    model = Solicitante
    form_class = SolicitanteForm
    nombre_plural = 'Solicitantes'
    nombre_singular = 'Solicitante'
    url_base = 'solicitante'


class SolicitanteLista(SolicitanteMixin, CatalogoLista):
    campos = ['nombre', 'email', 'dependencia']


class SolicitanteCrear(SolicitanteMixin, CatalogoCrear): pass
class SolicitanteEditar(SolicitanteMixin, CatalogoEditar): pass
class SolicitanteEliminar(SolicitanteMixin, CatalogoEliminar): pass
