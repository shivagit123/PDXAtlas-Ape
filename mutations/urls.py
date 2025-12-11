from django.urls import path,re_path
from . import views

urlpatterns = [
   
    
    path('plot-without-expression/', views.plotWithoutExpression, name='plot_without_expression'),
    path('sample-plot/', views.samplePlot, name='sample_plot'),

    path('plot-index/', views.plotIndex, name='plot_index'),
    path('plot/', views.plot, name='plot'),

    # remove table with expression 
    path('removegene/', views.removeGeneFromPlot, name='removeGene'),

    #remove table without expression 
    path('removesampleWO/', views.removeSampleFromPlotWO, name='removeSampleWO'),

    path('removesampleX/', views.removeSampleFromPlotX, name='removeSampleX'),
    path('addsampleX/', views.addSampleToPlotX, name='addSampleX'),
    
    # Functionalities in Mutation & CNV plot Page
    path('plot-mutation-cnv/', views.plotMutationCnv, name='plot_mutation_cnv'),
    path('plot-mutation-cnv-result/', views.plot_mutation_cnv_result, name='plot_mutation_cnv_result'),
    
    # Updated functions on Oct 13 2023
    path('removesampleNewTest/', views.removeSampleNewTest, name='removeSampleNewTest'),



   
] 
