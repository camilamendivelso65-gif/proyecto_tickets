from django.contrib import admin

from .models import CategoriaFalla, Solicitante, Tecnico, TicketSoporte

admin.site.register(CategoriaFalla)
admin.site.register(Tecnico)
admin.site.register(Solicitante)


@admin.register(TicketSoporte)
class TicketSoporteAdmin(admin.ModelAdmin):
    list_display = ('id', 'titulo', 'estado', 'prioridad', 'tecnico', 'fecha_creacion')
    list_filter = ('estado', 'prioridad')
    search_fields = ('titulo', 'descripcion')
