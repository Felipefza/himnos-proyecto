from typing import Any

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import ObjectDoesNotExist, QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from apiBiblia.models import (HistorialVersiculosActivos, Versiculos,
                              VersiculosActivos)
from apiHimnos.models import (Himnos, HimnosActivo, HistorialHimnosActivos,
                              ParrafoCoros, Parrafos)
from static.scripts.busqueda import BusquedaFuzz

from .forms import HimnoForm

fuzz: BusquedaFuzz = BusquedaFuzz()

# Create your views here.

@login_required(login_url='/administrador/')
def obtenerHimnos(request: HttpRequest) -> HttpResponse:
  himnos: QuerySet[Himnos] = Himnos.objects.all()
  himnos = himnos.order_by('numero')

  himnoActivo: HimnosActivo | None = HimnosActivo.objects.first()

  if himnoActivo:
    himnos      = himnos.exclude(himno_id=himnoActivo.himno_id_fk.himno_id)
    himnoActivo = Himnos.objects.get(himno_id=himnoActivo.himno_id_fk.himno_id)

  himnosDatos: list[Any] = list(himnos.values())

  datos = {
      'himnos': himnosDatos,
      'himnoActivo': himnoActivo,
      'himno_url': 'administrador'
  }

  numero: object | list[object] | None = request.GET.get(key="numero", default=None)
  titulo: object | list[object] | None = request.GET.get(key="titulo", default=None)
  letra: object | list[object] | None = request.GET.get(key="letra", default=None)
  ordenar: object | list[object] | None = request.GET.get(key="ordenar", default=None)

  if numero:
      datos['himnos'] = fuzz.buscarNumero(lista_himnos=datos['himnos'], palabra=str(numero))

  if titulo:
      datos['himnos'] = fuzz.buscarTitulo(lista_himnos=datos['himnos'], palabra=str(titulo))

  if letra:
      tempHimnos: list[Any] = datos['himnos'].copy()
      for item in datos['himnos']:
          parrafos: QuerySet[Parrafos] = Parrafos.objects.filter(himno_id_fk=item['himno_id'])
          lista_parrafos: list[Any] = list(parrafos.values_list())
          resultado: bool = fuzz.buscarLetra(lista_parrafos=lista_parrafos, palabra=str(letra))

          if not resultado:
              try:
                  parrafoCoros: QuerySet[ParrafoCoros] = ParrafoCoros.objects.filter(himno_id_fk=item['himno_id'])
                  lista_parrafoCoros: list[Any] = list(parrafoCoros.values_list())
                  resultado = fuzz.buscarLetra(lista_parrafos=lista_parrafoCoros, palabra=str(letra))
              except ObjectDoesNotExist:
                  ...

          if not resultado:
              tempHimnos.remove(item)

      datos['himnos'] = tempHimnos

  if ordenar:
      match ordenar:
          case 'numeroAscendente':
              datos['himnos'] = sorted(datos['himnos'], key=lambda d: d['numero'])
          case 'numeroDescendente':
              datos['himnos'] = sorted(datos['himnos'], key=lambda d: d['numero'], reverse=True)
          case 'tituloAscendente':
              datos['himnos'] = sorted(datos['himnos'], key=lambda d: d['titulo'])
          case 'tituloDescendente':
              datos['himnos'] = sorted(datos['himnos'], key=lambda d: d['titulo'], reverse=True)


  return render(
      request=request,
      template_name='apiAdmin/resultadosDinamicosHimnos.html',
      context=datos
  )


@login_required(login_url='/administrador/')
def listarHimnos(request: HttpRequest) -> HttpResponse:
    opcionesOrdenar: dict[str, str] = {
        'numeroAscendente': 'Ordenar por Número (Ascendente)',
        'numeroDescendente': 'Ordenar por Número (Descendente)',
        'tituloAscendente': 'Ordenar por Titulo (Ascendente)',
        'tituloDescendente': 'Ordenar por Titulo (Descendente)',
    }

    datos = {
        'opciones': opcionesOrdenar,
        'obtenerHimnos_url': 'ApiAdmin_obtenerHimnos',
    }

    return render(
        request=request,
        template_name='apiAdmin/listarHimnos.html',
        context=datos
    )


@login_required(login_url='/administrador/')
def opcionesHimno(request: HttpRequest, himno_id: int) -> HttpResponse:
  himno: Himnos = Himnos.objects.get(himno_id=himno_id)
  parrafos: QuerySet[Parrafos] = Parrafos.objects.filter(himno_id_fk=himno_id)
  parrafoCoro: QuerySet[ParrafoCoros] = ParrafoCoros.objects.filter(himno_id_fk=himno_id)

  coros_ids: list[Any] = list(parrafoCoro.values_list('numero_parrafo', flat=True))

  listaParrafos = list(parrafos.values())
  listaParrafoCoro = list(parrafoCoro.values())

  listaParrafos.extend(listaParrafoCoro)

  listaParrafosOrdenada = sorted(listaParrafos, key=lambda d: d['numero_parrafo'])

  parrafoIndex: int = 1

  for index, item in enumerate(listaParrafosOrdenada):
      if not (index + 1) in coros_ids:
          item['index'] = parrafoIndex
          parrafoIndex += 1

  activo: HimnosActivo | None = HimnosActivo.objects.first()
  esActivo: HimnosActivo | None

  try:
    esActivo = HimnosActivo.objects.get(himno_id_fk=himno_id)
  except ObjectDoesNotExist:
    esActivo = None

  datos = {
      'himno': himno,
      'parrafos': listaParrafosOrdenada,
      'coros_ids': coros_ids,
      'activo': activo,
      'esActivo': esActivo,
  }

  return render(request=request, template_name='apiAdmin/opciones.html', context=datos)


@login_required(login_url='/administrador/')
def eliminarHimno(request: HttpRequest, himno_id: int) -> HttpResponse:
    himno: Himnos = Himnos.objects.get(himno_id=himno_id)
    himno.delete()

    return redirect(to='ApiAdmin_listarHimnos')


@login_required(login_url='/administrador/')
def activarHimno(request: HttpRequest, himno_id: int) -> HttpResponse:
  existe: QuerySet[HimnosActivo] | None = HimnosActivo.objects.first()

  if not existe:
    himno: QuerySet[Himnos] = Himnos.objects.get(himno_id=himno_id)
    himnoActivo: HimnosActivo = HimnosActivo(himno_id_fk=himno)
    himnoActivo.save()

    historialHimnoActivo: HistorialHimnosActivos = HistorialHimnosActivos(historial_himno_id_fk=himno)
    historialHimnoActivo.save()

  return redirect('ApiAdmin_listarHimnos')


@login_required(login_url='/administrador/')
def desactivarHimno(request: HttpRequest, himno_id: int) -> HttpResponse:
  existe: QuerySet[HimnosActivo] | None = HimnosActivo.objects.get(himno_id_fk=himno_id)

  if existe:
    existe.delete()

  return redirect('ApiAdmin_listarHimnos')


@login_required(login_url='/administrador/')
def agregarHimno(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        try:
            numero: str | None | object = request.POST.get('numero')

            opcionParrafo: list[str] | None = request.POST.getlist('opcionParrafo')
            textoParrafos: list[str] | None = request.POST.getlist('textoParrafo')

            assert type(opcionParrafo) == list
            assert type(textoParrafos) == list

            himno_form: HimnoForm = HimnoForm(request.POST)
            himno: Himnos

            if himno_form.is_valid():
                himno_form.save()
                himno = Himnos.objects.get(numero=numero)
            else:
                return render(request=request, template_name='apiAdmin/agregarHimno.html')

            index: int = 1

            for parrafo, opcion in zip(textoParrafos, opcionParrafo):
                result: Parrafos | ParrafoCoros

                if opcion == 'parrafo':
                    result = Parrafos(parrafo=parrafo, numero_parrafo=index, himno_id_fk=himno)
                else:
                    result = ParrafoCoros(parrafo=parrafo, numero_parrafo=index, himno_id_fk=himno)

                result.save()
                index += 1

            return redirect('ApiAdmin_listarHimnos')

        except ValueError as e:
            print(e)
            return render(request=request, template_name='apiAdmin/agregarHimno.html')

        except AssertionError as e:
            print(e)
            return render(request=request, template_name='apiAdmin/agregarHimno.html')

    return render(request=request, template_name='apiAdmin/agregarHimno.html')


@login_required(login_url='/administrador/')
def modificarHimno(request: HttpRequest, himno_id: int) -> HttpResponse:
    if request.method == 'POST':
        try:
            numero: str | None | object = request.POST.get('numero')
            titulo: str | None | object = request.POST.get('titulo')

            opcionParrafo: list[str] | None = request.POST.getlist('opcionParrafo')
            textoParrafos: list[str] | None = request.POST.getlist('textoParrafo')

            if not numero or not titulo or not opcionParrafo or not textoParrafos:
                raise ValueError

            himno: Himnos = Himnos.objects.get(numero=numero)

            himno_form: HimnoForm = HimnoForm(data=request.POST, instance=himno)

            if himno_form.is_valid():
                himno_form.save()
            else:
                himno_form = HimnoForm()
                raise Exception

            parrafosEliminar: QuerySet[Parrafos] = Parrafos.objects.filter(himno_id_fk=himno_id)
            parrafoCorosEliminar: QuerySet[Parrafos] = ParrafoCoros.objects.filter(himno_id_fk=himno_id)

            for item in parrafosEliminar:
                item.delete()

            for item in parrafoCorosEliminar:
                item.delete()


            index: int = 1

            for parrafo, opcion in zip(textoParrafos, opcionParrafo):
                result: Parrafos | ParrafoCoros

                if opcion == 'parrafo':
                    result = Parrafos(parrafo=parrafo, numero_parrafo=index, himno_id_fk=himno)
                else:
                    result = ParrafoCoros(parrafo=parrafo, numero_parrafo=index, himno_id_fk=himno)

                result.save()
                index += 1

            return redirect('ApiAdmin_listarHimnos')

        except ObjectDoesNotExist as e:
            print(e)

        except ValueError as e:
            print(e)


    himno: Himnos = Himnos.objects.get(himno_id=himno_id)
    parrafos: QuerySet[Parrafos] = Parrafos.objects.filter(himno_id_fk=himno_id)
    parrafoCoro: QuerySet[ParrafoCoros] = ParrafoCoros.objects.filter(himno_id_fk=himno_id)

    coros_ids: list[Any] = list(parrafoCoro.values_list('numero_parrafo', flat=True))

    listaParrafos = list(parrafos.values())
    listaParrafoCoro = list(parrafoCoro.values())

    listaParrafos.extend(listaParrafoCoro)

    listaParrafosOrdenada = sorted(listaParrafos, key=lambda d: d['numero_parrafo'])

    parrafoIndex: int = 1

    for index, item in enumerate(listaParrafosOrdenada):
        if not (index + 1) in coros_ids:
            item['index'] = parrafoIndex
            parrafoIndex += 1

    datos = {
        'himno': himno,
        'parrafos': listaParrafosOrdenada,
        'coros_ids': coros_ids,
    }

    return render(request=request, template_name='apiAdmin/modificarHimno.html', context=datos)


def autentificacion(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('ApiAdmin_listarHimnos')

    if request.method == "GET":
        usuario:    str | None | object = request.GET.get('usuario')
        contrasena: str | None | object = request.GET.get('contrasena')

        user: object | None = authenticate(request=request, username=usuario, password=contrasena)

        if user is not None:
            login(request=request, user=user)
            return redirect('ApiAdmin_listarHimnos')

    return render(request=request, template_name="apiAdmin/autentificacion.html")


@login_required(login_url='/administrador/')
def logoutAdmin(request: HttpRequest) -> HttpResponse:
    logout(request=request)
    return redirect('home')


def obtenerCantidadCapitulos(nombreLibro: str) -> int:
    cantidad: int

    try:
        cantidad = Versiculos.objects.filter(nombreLibro=nombreLibro, versiculo=1).count()

    except ObjectDoesNotExist as e:
        print(e)
        cantidad = 0

    return cantidad


def obtenerCantidadVersiculos(nombreLibro: str, numeroCapitulo: int) -> int:
    cantidad: int

    try:
        cantidad = Versiculos.objects.filter(nombreLibro=nombreLibro, capitulo=numeroCapitulo).count()

    except ObjectDoesNotExist as e:
        print(e)
        cantidad = 0

    return cantidad


def agregarVersiculosActivos(request: HttpRequest) -> HttpResponse:
    datos = {}

    nombreLibros: QuerySet[Versiculos] = Versiculos.objects.filter(capitulo=1, versiculo=1)
    datos['libros'] = nombreLibros

    datos['hayVersiculoActivo'] = False

    datos['versiculoActivo'] = {
        'versiculos_activos_comienzo_fk': {
            'libro':        1,
            'capitulo':     1,
            'versiculo':    1,
            'nombreLibro': 'Génesis',
        },
        'versiculos_activos_fin_fk': {
            'libro':        1,
            'capitulo':     1,
            'versiculo':    2,
            'nombreLibro': 'Génesis',
        }
    }

    datos['cantidadCapitulos']  = [ index for index in range(1, obtenerCantidadCapitulos('Génesis')     + 1) ]
    datos['cantidadVersiculos'] = [ index for index in range(1, obtenerCantidadVersiculos('Génesis', 1) + 1) ]

    if request.method == 'POST':
        if request.POST.get('accion') == 'eliminar':
            return desactivarVersiculosActivos(request)

        numeroCapituloInt:          int
        numeroVersiculoComienzoInt: int
        numeroVersiculoFinInt:      int

        versiculoAEliminar: QuerySet[VersiculosActivos] | None

        nombreLibro:             str | None | object = request.POST.get(key='nombreLibro',             default=None)
        numeroCapitulo:          str | None | object = request.POST.get(key='numeroCapitulo',          default=None)
        numeroVersiculoComienzo: str | None | object = request.POST.get(key='numeroVersiculoComienzo', default=None)
        numeroVersiculoFin:      str | None | object = request.POST.get(key='numeroVersiculoFin',      default=None)

        try:
            assert type(numeroCapitulo)          == str \
               and type(numeroVersiculoComienzo) == str \
               and type(numeroVersiculoFin)      == str

            numeroCapituloInt          = int(numeroCapitulo)
            numeroVersiculoComienzoInt = int(numeroVersiculoComienzo)
            numeroVersiculoFinInt      = int(numeroVersiculoFin)

        except AssertionError as e:
            print(e)
            return render(request=request, template_name='apiAdmin/opcionesBiblia.html', context=datos)

        versiculosComienzo: Versiculos | None = Versiculos.objects.get(nombreLibro=nombreLibro, capitulo=numeroCapituloInt, versiculo=numeroVersiculoComienzoInt)
        versiculosFin:      Versiculos | None = Versiculos.objects.get(nombreLibro=nombreLibro, capitulo=numeroCapituloInt, versiculo=numeroVersiculoFinInt)

        if versiculosComienzo and versiculosFin:
            try:
                assert versiculosComienzo.versiculo < versiculosFin.versiculo
                versiculoAEliminar = VersiculosActivos.objects.all()

                if versiculoAEliminar:
                    versiculoAEliminar.delete()

                versiculosActivos: VersiculosActivos = VersiculosActivos(versiculos_activos_comienzo_fk=versiculosComienzo, versiculos_activos_fin_fk=versiculosFin)
                versiculosActivos.save()

                historialVersiculosActivos: HistorialVersiculosActivos = HistorialVersiculosActivos(historial_comienzo_fk=versiculosComienzo, historial_fin_fk=versiculosFin)
                historialVersiculosActivos.save()

            except AssertionError as e:
                print(e)

    versiculoActivoActual: VersiculosActivos | None = VersiculosActivos.objects.first()

    if versiculoActivoActual is not None:
        datos['hayVersiculoActivo'] = True

        try:
            assert type(versiculoActivoActual.versiculos_activos_comienzo_fk) == Versiculos
            assert type(versiculoActivoActual.versiculos_activos_fin_fk)      == Versiculos

        except AssertionError as e:
            print(e)
            return render(request=request, template_name='apiAdmin/opcionesBiblia.html', context=datos)

        libroVersiculoComienzo:       int = versiculoActivoActual.versiculos_activos_comienzo_fk.libro
        nombreLibroVersiculoComienzo: str = versiculoActivoActual.versiculos_activos_comienzo_fk.nombreLibro
        capituloVersiculoComienzo:    int = versiculoActivoActual.versiculos_activos_comienzo_fk.capitulo
        versiculoComienzo:            int = versiculoActivoActual.versiculos_activos_comienzo_fk.versiculo
        versiculoFin:                 int = versiculoActivoActual.versiculos_activos_fin_fk.versiculo

        datos['versiculoActivo'] = {
            'versiculos_activos_comienzo_fk': {
                'libro':       libroVersiculoComienzo,
                'capitulo':    capituloVersiculoComienzo,
                'versiculo':   versiculoComienzo,
                'nombreLibro': nombreLibroVersiculoComienzo,
            },
            'versiculos_activos_fin_fk': {
                'libro':       libroVersiculoComienzo,
                'capitulo':    capituloVersiculoComienzo,
                'versiculo':   versiculoFin,
                'nombreLibro': nombreLibroVersiculoComienzo,
            }
        }

        datos['cantidadCapitulos']  = [ index for index in range(1, obtenerCantidadCapitulos(nombreLibroVersiculoComienzo)                             + 1) ]
        datos['cantidadVersiculos'] = [ index for index in range(1, obtenerCantidadVersiculos(nombreLibroVersiculoComienzo, capituloVersiculoComienzo) + 1) ]

    return render(request=request, template_name='apiAdmin/opcionesBiblia.html', context=datos)


def opcionesBiblia(request: HttpRequest, libro: str = 'Génesis', capitulo: int = 1) -> HttpResponse:
    datos = {}

    nombreLibros: QuerySet[Versiculos] = Versiculos.objects.filter(capitulo=1, versiculo=1)
    datos['libros'] = nombreLibros

    versiculoActivoActual: VersiculosActivos | None = VersiculosActivos.objects.first()

    if versiculoActivoActual is not None:
        datos['hayVersiculoActivo'] = True
    else:
        datos['hayVersiculoActivo'] = False

    versiculoQuery: Versiculos = Versiculos.objects.get(nombreLibro=libro, capitulo=capitulo, versiculo=1)

    datos['versiculoActivo'] = {
        'versiculos_activos_comienzo_fk': {
            'libro':        versiculoQuery.libro,
            'capitulo':     capitulo,
            'versiculo':    1,
            'nombreLibro':  libro,
        },
        'versiculos_activos_fin_fk': {
            'libro':        versiculoQuery.libro,
            'capitulo':     capitulo,
            'versiculo':    2,
            'nombreLibro':  libro,
        }
    }

    datos['cantidadCapitulos']  = [ index for index in range(1, obtenerCantidadCapitulos(libro)            + 1) ]
    datos['cantidadVersiculos'] = [ index for index in range(1, obtenerCantidadVersiculos(libro, capitulo) + 1) ]

    return render(request=request, template_name='apiAdmin/opcionesBiblia.html', context=datos)


def desactivarVersiculosActivos(request: HttpRequest) -> HttpResponse:
    versiculoAEliminar: QuerySet[VersiculosActivos] = VersiculosActivos.objects.all()

    if versiculoAEliminar:
        versiculoAEliminar.delete()

    return redirect('ApiAdmin_opcionesBiblia')

