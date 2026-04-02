from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import *
from django.conf.urls.static import static
from rest_framework_nested import routers

router = DefaultRouter()
router.register(r'projects', ProjectViewSet, basename='project')
router.register(r'process-types', ProcessTypeViewSet, basename='process-type')
router.register(r"aoi-methods", AOIMethodViewSet, basename="aoimethod")
router.register(r"sensors", SensorViewSet, basename="sensor")
router.register(r"mosaic-types", MosaicTypeViewSet, basename="mosaictype")
router.register(r"aditional-variables", AditionalVariableViewSet, basename="aditional-variable")
router.register(r'sampling-options', SamplingOptionsViewSet, basename='sampling-options')
router.register(r'sampling', SamplingViewSet, basename='sampling')
router.register(r'projects/(?P<project_id>\d+)/sampling', SamplingViewSet, basename='project-sampling')

urlpatterns = [
    path('', include(router.urls)),

    # Endpoint para obtener la URL del mosaico del proyecto
    path('projects/map/<int:project_id>/', ProjectMapView.as_view(), name='project-map'), 

    # Subir un archivo de muestreo a un proyecto
    path(
        'projects/<int:project_id>/upload-sampling/', 
        SamplingViewSet.as_view({'post': 'upload_sampling'}), 
        name='upload-sampling'
    ),

    path(
        'projects/<int:project_id>/upload-sampling/<int:pk>/properties/', 
        SamplingViewSet.as_view({'get': 'properties', 'post': 'properties'}), 
        name='sampling-properties'
    ),

    path('projects/<int:project_id>/download-sampling/', DownloadSamplingGeojsonView.as_view(), name='download_sampling'),

    path('projects/<int:project_id>/initial-dashboard-data/', InitialDashboardDataView.as_view()),

    path('projects/<int:project_id>/generate-analyses/', GenerateAnalysisClasificationView.as_view()),

    path('', include(router.urls)),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
