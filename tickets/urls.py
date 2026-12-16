from django.urls import path

from . import views

urlpatterns = [
    # Panel
    path('', views.panel, name='panel'),

    # Tickets
    path('tickets/', views.ticket_lista, name='ticket_lista'),
    path('tickets/nuevo/', views.ticket_crear, name='ticket_crear'),
    path('tickets/<int:pk>/', views.ticket_detalle, name='ticket_detalle'),
    path('tickets/<int:pk>/editar/', views.ticket_editar, name='ticket_editar'),
    path('tickets/<int:pk>/eliminar/', views.ticket_eliminar, name='ticket_eliminar'),
    path('tickets/<int:pk>/estado/', views.ticket_cambiar_estado, name='ticket_cambiar_estado'),

    # Categorías de falla
    path('categorias/', views.CategoriaLista.as_view(), name='categoria_lista'),
    path('categorias/nueva/', views.CategoriaCrear.as_view(), name='categoria_crear'),
    path('categorias/<int:pk>/editar/', views.CategoriaEditar.as_view(), name='categoria_editar'),
    path('categorias/<int:pk>/eliminar/', views.CategoriaEliminar.as_view(), name='categoria_eliminar'),

    # Técnicos
    path('tecnicos/', views.TecnicoLista.as_view(), name='tecnico_lista'),
    path('tecnicos/nuevo/', views.TecnicoCrear.as_view(), name='tecnico_crear'),
    path('tecnicos/<int:pk>/editar/', views.TecnicoEditar.as_view(), name='tecnico_editar'),
    path('tecnicos/<int:pk>/eliminar/', views.TecnicoEliminar.as_view(), name='tecnico_eliminar'),

    # Solicitantes
    path('solicitantes/', views.SolicitanteLista.as_view(), name='solicitante_lista'),
    path('solicitantes/nuevo/', views.SolicitanteCrear.as_view(), name='solicitante_crear'),
    path('solicitantes/<int:pk>/editar/', views.SolicitanteEditar.as_view(), name='solicitante_editar'),
    path('solicitantes/<int:pk>/eliminar/', views.SolicitanteEliminar.as_view(), name='solicitante_eliminar'),
]
