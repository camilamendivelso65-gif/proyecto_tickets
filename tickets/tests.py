from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import CategoriaFalla, Solicitante, Tecnico, TicketSoporte


class BaseTestCase(TestCase):
    def setUp(self):
        self.categoria = CategoriaFalla.objects.create(nombre='Red')
        self.solicitante = Solicitante.objects.create(
            nombre='Ana', email='ana@centro.edu', dependencia='Laboratorio')
        self.tecnico = Tecnico.objects.create(nombre='Luis', email='luis@centro.edu')

    def crear_ticket(self, **extra):
        datos = dict(titulo='Sin internet', descripcion='No hay red',
                     categoria=self.categoria, solicitante=self.solicitante)
        datos.update(extra)
        return TicketSoporte(**datos)


class ReglasDeNegocioTests(BaseTestCase):
    def test_no_cerrar_sin_tecnico(self):
        t = self.crear_ticket(estado='CERRADO', diagnostico_solucion='Listo',
                              fecha_cierre=date.today())
        with self.assertRaises(ValidationError) as e:
            t.full_clean()
        self.assertIn('tecnico', e.exception.message_dict)

    def test_no_cerrar_sin_diagnostico(self):
        t = self.crear_ticket(estado='CERRADO', tecnico=self.tecnico,
                              fecha_cierre=date.today())
        with self.assertRaises(ValidationError) as e:
            t.full_clean()
        self.assertIn('diagnostico_solucion', e.exception.message_dict)

    def test_fecha_cierre_no_anterior_a_creacion(self):
        t = self.crear_ticket(estado='CERRADO', tecnico=self.tecnico,
                              diagnostico_solucion='Cable cambiado',
                              fecha_creacion=date.today(),
                              fecha_cierre=date.today() - timedelta(days=1))
        with self.assertRaises(ValidationError) as e:
            t.full_clean()
        self.assertIn('fecha_cierre', e.exception.message_dict)

    def test_ticket_cerrado_valido(self):
        t = self.crear_ticket(estado='CERRADO', tecnico=self.tecnico,
                              diagnostico_solucion='Cable cambiado',
                              fecha_cierre=date.today())
        t.full_clean()  # no debe lanzar error

    def test_tecnico_inactivo_no_asignable(self):
        self.tecnico.activo = False
        self.tecnico.save()
        t = self.crear_ticket(tecnico=self.tecnico)
        with self.assertRaises(ValidationError):
            t.full_clean()


class VistasTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.usuario = User.objects.create_user('camila', password='clave12345')

    def test_vistas_protegidas_redirigen_a_login(self):
        for nombre in ['panel', 'ticket_lista', 'ticket_crear', 'categoria_lista',
                       'tecnico_lista', 'solicitante_lista']:
            r = self.client.get(reverse(nombre))
            self.assertEqual(r.status_code, 302, nombre)
            self.assertIn('/login/', r['Location'])

    def test_login_y_panel_con_conteo(self):
        self.crear_ticket().save()
        self.crear_ticket(titulo='Otro problema').save()
        self.assertTrue(self.client.login(username='camila', password='clave12345'))
        r = self.client.get(reverse('panel'))
        self.assertEqual(r.status_code, 200)
        abiertos = next(e for e in r.context['estados'] if e['codigo'] == 'ABIERTO')
        self.assertEqual(abiertos['total'], 2)

    def test_filtros_estado_y_prioridad(self):
        self.crear_ticket(titulo='Ticket A', prioridad='ALTA').save()
        self.crear_ticket(titulo='Ticket B', prioridad='BAJA', estado='EN_PROCESO').save()
        self.client.login(username='camila', password='clave12345')
        r = self.client.get(reverse('ticket_lista'), {'prioridad': 'ALTA'})
        self.assertEqual(len(r.context['tickets']), 1)
        r = self.client.get(reverse('ticket_lista'), {'estado': 'EN_PROCESO'})
        self.assertEqual(r.context['tickets'][0].titulo, 'Ticket B')

    def test_crud_ticket(self):
        self.client.login(username='camila', password='clave12345')
        datos = {'titulo': 'Proyector dañado', 'descripcion': 'No enciende',
                 'categoria': self.categoria.pk, 'solicitante': self.solicitante.pk,
                 'prioridad': 'MEDIA', 'estado': 'ABIERTO',
                 'fecha_creacion': date.today().isoformat()}
        r = self.client.post(reverse('ticket_crear'), datos)
        ticket = TicketSoporte.objects.get(titulo='Proyector dañado')
        self.assertRedirects(r, reverse('ticket_detalle', args=[ticket.pk]))

        datos['estado'] = 'CERRADO'   # sin técnico ni diagnóstico: debe rechazarse
        r = self.client.post(reverse('ticket_editar', args=[ticket.pk]), datos)
        self.assertEqual(r.status_code, 200)
        ticket.refresh_from_db()
        self.assertEqual(ticket.estado, 'ABIERTO')

        r = self.client.post(reverse('ticket_eliminar', args=[ticket.pk]))
        self.assertFalse(TicketSoporte.objects.filter(pk=ticket.pk).exists())

    def test_cambiar_estado_respeta_reglas(self):
        ticket = self.crear_ticket()
        ticket.save()
        self.client.login(username='camila', password='clave12345')
        self.client.post(reverse('ticket_cambiar_estado', args=[ticket.pk]), {'estado': 'CERRADO'})
        ticket.refresh_from_db()
        self.assertEqual(ticket.estado, 'ABIERTO')

        ticket.tecnico = self.tecnico
        ticket.diagnostico_solucion = 'Reinicio del router'
        ticket.save()
        self.client.post(reverse('ticket_cambiar_estado', args=[ticket.pk]), {'estado': 'CERRADO'})
        ticket.refresh_from_db()
        self.assertEqual(ticket.estado, 'CERRADO')
        self.assertIsNotNone(ticket.fecha_cierre)

    def test_catalogos_crud_y_proteccion(self):
        self.client.login(username='camila', password='clave12345')
        r = self.client.post(reverse('categoria_crear'), {'nombre': 'Software', 'descripcion': ''})
        self.assertEqual(r.status_code, 302)
        self.crear_ticket().save()
        # La categoría "Red" tiene un ticket: no debe poder borrarse
        self.client.post(reverse('categoria_eliminar', args=[self.categoria.pk]))
        self.assertTrue(CategoriaFalla.objects.filter(pk=self.categoria.pk).exists())
        for nombre in ['categoria_lista', 'tecnico_lista', 'solicitante_lista']:
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_logout(self):
        self.client.login(username='camila', password='clave12345')
        self.client.post(reverse('logout'))
        self.assertEqual(self.client.get(reverse('panel')).status_code, 302)


class FechaCreacionTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        User.objects.create_user('camila', password='clave12345')
        self.client.login(username='camila', password='clave12345')

    def datos(self, fecha):
        return {'titulo': 'Proyector dañado', 'descripcion': 'No enciende',
                'categoria': self.categoria.pk, 'solicitante': self.solicitante.pk,
                'prioridad': 'MEDIA', 'estado': 'ABIERTO',
                'fecha_creacion': fecha.isoformat()}

    def test_crear_con_fecha_pasada_se_rechaza(self):
        ayer = date.today() - timedelta(days=1)
        r = self.client.post(reverse('ticket_crear'), self.datos(ayer))
        self.assertEqual(r.status_code, 200)
        self.assertIn('fecha_creacion', r.context['form'].errors)
        self.assertEqual(TicketSoporte.objects.count(), 0)

    def test_crear_con_fecha_de_hoy_o_futura(self):
        r = self.client.post(reverse('ticket_crear'), self.datos(date.today()))
        self.assertEqual(r.status_code, 302)
        r = self.client.post(reverse('ticket_crear'), self.datos(date.today() + timedelta(days=2)))
        self.assertEqual(r.status_code, 302)

    def test_editar_a_fecha_pasada_se_rechaza(self):
        t = self.crear_ticket(); t.save()
        ayer = date.today() - timedelta(days=1)
        r = self.client.post(reverse('ticket_editar', args=[t.pk]), self.datos(ayer))
        self.assertEqual(r.status_code, 200)
        t.refresh_from_db()
        self.assertEqual(t.fecha_creacion, date.today())

    def test_editar_ticket_antiguo_sin_cambiar_fecha(self):
        antigua = date.today() - timedelta(days=10)
        t = self.crear_ticket(fecha_creacion=antigua); t.save()
        r = self.client.post(reverse('ticket_editar', args=[t.pk]), self.datos(antigua))
        self.assertEqual(r.status_code, 302)


class TecnicoEnProcesoTests(BaseTestCase):
    def test_en_proceso_sin_tecnico_se_rechaza(self):
        t = self.crear_ticket(estado='EN_PROCESO')
        with self.assertRaises(ValidationError) as e:
            t.full_clean()
        self.assertIn('tecnico', e.exception.message_dict)

    def test_en_proceso_con_tecnico_es_valido(self):
        t = self.crear_ticket(estado='EN_PROCESO', tecnico=self.tecnico)
        t.full_clean()

    def test_abierto_sin_tecnico_es_valido(self):
        self.crear_ticket(estado='ABIERTO').full_clean()


class EliminarCatalogosTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        User.objects.create_user('camila', password='clave12345')
        self.client.login(username='camila', password='clave12345')

    def test_eliminar_tecnico_sin_tickets(self):
        self.client.post(reverse('tecnico_eliminar', args=[self.tecnico.pk]))
        self.assertFalse(Tecnico.objects.filter(pk=self.tecnico.pk).exists())

    def test_eliminar_tecnico_con_tickets_deja_tickets_sin_tecnico(self):
        t = self.crear_ticket(tecnico=self.tecnico); t.save()
        self.client.post(reverse('tecnico_eliminar', args=[self.tecnico.pk]))
        t.refresh_from_db()
        self.assertIsNone(t.tecnico)

    def test_eliminar_categoria_y_solicitante_sin_tickets(self):
        otra = CategoriaFalla.objects.create(nombre='Software')
        otro = Solicitante.objects.create(nombre='Pedro', email='p@centro.edu', dependencia='Aula')
        r = self.client.post(reverse('categoria_eliminar', args=[otra.pk]), follow=True)
        self.assertFalse(CategoriaFalla.objects.filter(pk=otra.pk).exists())
        self.assertContains(r, 'eliminado')
        self.client.post(reverse('solicitante_eliminar', args=[otro.pk]))
        self.assertFalse(Solicitante.objects.filter(pk=otro.pk).exists())

    def test_categoria_y_solicitante_con_tickets_muestran_mensaje(self):
        self.crear_ticket().save()
        r = self.client.post(reverse('categoria_eliminar', args=[self.categoria.pk]), follow=True)
        self.assertContains(r, 'No se puede eliminar')
        r = self.client.post(reverse('solicitante_eliminar', args=[self.solicitante.pk]), follow=True)
        self.assertContains(r, 'No se puede eliminar')
        self.assertTrue(CategoriaFalla.objects.filter(pk=self.categoria.pk).exists())
