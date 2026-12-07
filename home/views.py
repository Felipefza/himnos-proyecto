from datetime import date, datetime

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from apiBiblia.models import (HistorialVersiculosActivos, Versiculos,
                              VersiculosActivos)
from apiHimnos.models import Himnos, HimnosActivo, HistorialHimnosActivos

# Create your views here.


def home(request: HttpRequest) -> HttpResponse:
    himnoActivo:       HimnosActivo      | None = HimnosActivo.objects.first()
    versiculosActivos: VersiculosActivos | None = VersiculosActivos.objects.first()

    datos = {
        'himnoActivo':       himnoActivo,
        'versiculosActivos': versiculosActivos,
    }

    fecha: str | None | object = request.GET.get('fecha')

    if type(fecha) == str:
        try:
            fecha_datetime: datetime = datetime.strptime(fecha, '%B %d, %Y')

            historialHimnosActivos:     HistorialHimnosActivos     = historial_himnos(fecha_datetime)
            historialVersiculosActivos: HistorialVersiculosActivos = historial_versiculos(fecha_datetime)

            datos['historial'] = {
                'himnos':     historialHimnosActivos,
                'versiculos': historialVersiculosActivos
            }
        except ValueError:
            ...

    return render(
        request=request,
        template_name="home/index.html",
        context=datos
    )


def historial_himnos(fecha: datetime) -> HistorialHimnosActivos:
    return HistorialHimnosActivos.objects.filter(historial_fecha=fecha)


def historial_versiculos(fecha: datetime) -> HistorialVersiculosActivos:
    return HistorialVersiculosActivos.objects.filter(historial_fecha=fecha).last()





