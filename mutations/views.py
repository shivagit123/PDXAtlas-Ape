from django.shortcuts import render
from .models import * 
from pdx.models import * 
from clinical.models import *
from django.db import connection

import os
import time
import json
import pandas as pd
import warnings
from dal import autocomplete
import plotly.graph_objs as go
import plotly.offline as opy
import pyoncoprint
import matplotlib.pyplot as plt
from plotly.subplots import make_subplots
from pmcdb_public.settings import BASE_DIR
from pdx.views import draw_cnv_fig_call
from django.http import JsonResponse
from matplotlib.patches import Patch

# Suppress FutureWarning about downcasting in pandas replace
warnings.filterwarnings('ignore', category=FutureWarning, message='.*Downcasting behavior in `replace`.*')

# Set matplotlib backend for non-interactive environments
os.environ['MPLBACKEND'] = 'Agg'
import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['font.family'] = 'Arial'

# Initialize global variables
global addableTreatment, allMarkers, addableMarkers, sample_gene_df
global allSamples, allHost, allSamplesPdx

# Initialize global variables for gene names and sample IDs
def get_all_gene_names():
    """
    Get all unique gene names from both gene_details_merged and gene_details tables.
    Returns a sorted list of gene names.
    """
    from mutations.models import Gene_Details_All
    gene_names_set = set()
    # Get from merged table
    for gene in Gene_Details.objects.all():
        if gene.gene_name:
            gene_names_set.add(gene.gene_name)
    # Get from all table (excluding duplicates from merged)
    merged_symbols = set(Gene_Details.objects.values_list('gene_symbol', flat=True))
    for gene in Gene_Details_All.objects.exclude(gene_symbol__in=merged_symbols):
        if gene.gene_name:
            gene_names_set.add(gene.gene_name)
    gene_names_list = list(gene_names_set)
    gene_names_list.sort()
    return gene_names_list

geneNames = Gene_Details.objects.all()
newGeneNames_ex = get_all_gene_names()

newSampleID = list(Pdx.objects.values_list('pdx_id', flat=True))
newSampleID.sort()

# Define available treatment options
allTreatment = ['NONE', 'ADT', 'DOCETAXEL', 'PRRT LUTATE AND Y-TATE', 'OCTREOTIDE',
                'ABIRATERONE', 'CABAZITAXEL', 'ENZALUTAMIDE', 'LUTETIUM PSMA',
                'PEMBROLIZUMAB', 'NAVELBINE', 'CARBOPLATIN PLUS ETOPOSIDE']
addableTreatment = []

allMarkers = ['AR', 'PSA', 'PSMA', 'NE', 'ERG']
addableMarkers = []

# Define treatment display names mapping
TREATMENT_DISPLAY_NAMES = {
    'ADT': 'ADT',
    'DOCETAXEL': 'Docetaxel',
    'PRRT LUTATE AND Y-TATE': 'PRRT LuTate and Y-Tate',
    'OCTREOTIDE': 'Octreotide',
    'ABIRATERONE': 'Abiraterone',
    'CABAZITAXEL': 'Cabazitaxel',
    'ENZALUTAMIDE': 'Enzalutamide',
    'LUTETIUM PSMA': 'Lutetium Psma',
    'PEMBROLIZUMAB': 'Pembrolizumab',
    'NAVELBINE': 'Navelbine',
    'CARBOPLATIN PLUS ETOPOSIDE': 'Carboplatin Plus Etoposide'
}

# Initialize global variables with None - will be loaded when needed
sample_gene_df = None
newGeneNames = []
allSamples = []
allSamplesPdx = []
allHost = ['Testosterone supplemented', 'Castrate']

def initialize_global_data():
    """Initialize global data variables"""
    global sample_gene_df, newGeneNames, allSamples, allSamplesPdx
    
    if sample_gene_df is None:
        try:
            # Load gene expression data for boxplot
            total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/gene_heatmap.csv')
            sample_gene_df = pd.read_csv(total_path)
            sample_gene_df['sample_name'] = sample_gene_df['sample_name'].map(lambda x: str(x)[1:])
            newGeneNames = sample_gene_df.columns.tolist()[1:]  # total gene list with expression value
            
            # Define global sample lists
            allSamples = sample_gene_df['sample_name'].values.tolist()  # samples with expression data
            
            # Define global PDX sample list
            allSamplesPdx = list(Pdx.objects.values_list("pdx_id", flat=True).distinct())  # all PDX samples in database
        except Exception as e:
            print(f"Warning: Could not initialize global data: {e}")
            # Set default values if initialization fails
            newGeneNames = []
            allSamples = []
            allSamplesPdx = []

def getSplit(sampleIdSelect):
    """
    Split and validate sample IDs from user input.
    
    Args:
        sampleIdSelect: String containing sample IDs, one per line
        
    Returns:
        tuple: (list of valid samples, list of not matched samples)
    """
    # Initialize global data if not already loaded
    initialize_global_data()
    
    textSample = []
    notMatchSample = []
    currentSample = []
    
    if sampleIdSelect:
        sampleIdSelect = sampleIdSelect.splitlines()
        for i in sampleIdSelect:
            i = i.strip()
            textSample.append(i)
            
    for i in textSample:
        if i in allSamples:
            currentSample.append(i)
        else:
            notMatchSample.append(i)
    return currentSample, notMatchSample

def getPdxExpressionSub(currentSample):
    """
    Generate boxplot for PDX expression data.
    
    Args:
        currentSample: List of sample IDs to plot
        
    Returns:
        str: HTML div containing the plotly figure
    """
    total_path = os.path.join(BASE_DIR, 'pdx/analysedDataset/out_sampleID.csv')
    df = pd.read_csv(total_path)

    # Match sample IDs and create boxplot
    match_sample_l = []
    for i in currentSample:
        match_sample_l.append(str("M"+i))
    
    figure = go.Figure()
    for j in range(0, len(currentSample)):
        figure.add_trace(go.Box(y=df[match_sample_l[j]].values, name=currentSample[j]))
    
    # Configure plot layout
    figure.update_layout(
        xaxis=dict(title_text="Sample Name", title_font={"size": 17}, title_standoff=25),
        yaxis=dict(title_text="Expression values (in Counts per Million)", title_standoff=25),
        hoverlabel=dict(align='left')
    )
   
    div = opy.plot(figure, auto_open=False, output_type='div',filename=f"expression_boxplot_{len(currentSample)}samples")
    return div

def getexpressionDf(currentSamples, gList):
    """
    Get expression data for specified samples and genes.
    
    Args:
        currentSamples: List of sample IDs
        gList: List of gene symbols
        
    Returns:
        pandas.DataFrame: Expression data matrix
    """
    # Initialize global data if not already loaded
    initialize_global_data()
    
    # Create result DataFrame
    heatmap_df = pd.DataFrame(currentSamples, columns=['sample_name'])
    heatmap_df.set_index(['sample_name'], inplace=True)
   
    global currentGene, sample_gene_df
    
    # Create a working copy of the global sample_gene_df
    working_df = sample_gene_df.copy()
    working_df.set_index(['sample_name'], inplace=True)
    
    # Extract expression values for selected genes and samples
    # Reindex working_df to preserve the order of currentSamples and extract only needed genes
    working_df_filtered = working_df.reindex(currentSamples)
    for gene in gList:
        if gene in working_df_filtered.columns:
            heatmap_df[gene] = working_df_filtered[gene]
    
    # Sort index for consistency (will be reindexed in heatmapAll if needed)
    heatmap_df = heatmap_df.sort_index()
    currentGene = list(working_df.columns)
    return heatmap_df

def getarDf(currentSamples, currentMarkers):
    """
    Get biomarker data for specified samples.
    
    Args:
        currentSamples: List of sample IDs
        currentMarkers: List of biomarker names
        
    Returns:
        pandas.DataFrame: Biomarker data matrix
    """
    # Ensure currentMarkers is a list
    if isinstance(currentMarkers, set):
        currentMarkers = list(currentMarkers)
    elif not isinstance(currentMarkers, list):
        currentMarkers = [currentMarkers]
    
    # Query biomarker data
    sqlAr = "SELECT p.id, pb.id, p.pdx_id, pb.markers_ar, pb.markers_psa, pb.markers_psma, pb.markers_ne, pb.markers_erg FROM  pdx_biomarkers pb, pdx_details p where p.id=pb.id and p.pdx_id in (%s)" % (
        ','.join(['%s'] * len(currentSamples)))
    cur = connection.cursor()
    cur.execute(sqlAr, currentSamples)
    
    names=['id','id','pdx_id','AR','PSA','PSMA','NE','ERG']
    rows = cur.fetchall()
    global arDf
    arDf = pd.DataFrame(rows, columns=names)
    arDf.set_index(['pdx_id'],inplace=True)
    arDf = arDf[arDf.index.isin(currentSamples)]
    arDf = arDf[currentMarkers].sort_index()

    return arDf

def getclinicalDf(currentSamples, currentTreatment):
    # Ensure currentTreatment is a list
    if isinstance(currentTreatment, set):
        currentTreatment = list(currentTreatment)
    elif not isinstance(currentTreatment, list):
        currentTreatment = [currentTreatment]
    
    allTreatment = ['NONE', 'ADT', 'DOCETAXEL', 'PRRT LUTATE AND Y-TATE', 'OCTREOTIDE',
                'ABIRATERONE', 'CABAZITAXEL', 'ENZALUTAMIDE', 'LUTETIUM PSMA',
                'PEMBROLIZUMAB', 'NAVELBINE', 'CARBOPLATIN PLUS ETOPOSIDE']
    
    sqlClinical = "SELECT p.pdx_id, p.sample_id, c.sample_id, c.treatment_prior_to_specimen_collection FROM clinical_details c, pdx_details p WHERE p.sample_id = c.sample_id and p.pdx_id in (%s)" % (
        ','.join(['%s'] * len(currentSamples)))
        
    cur = connection.cursor()
    cur.execute(sqlClinical, currentSamples)
    names=[x[0] for x in cur.description] 
    rows = cur.fetchall()
    global clinicalDf
    clinicalDf = pd.DataFrame(rows, columns=names)
    clinicalDf.set_index(['pdx_id'],inplace=True)
    clinicalDf = clinicalDf[clinicalDf.index.isin(currentSamples)]
    clinicalDf = clinicalDf.drop(columns=['sample_id', 'sample_id'])

    treatmentDf = pd.DataFrame(index=currentSamples)
    for treatment in currentTreatment:
        treatmentDf[treatment] = 'N'

    # Process treatment records for each sample
    for idx in clinicalDf.index:
        treatment_str = clinicalDf.loc[idx, 'treatment_prior_to_specimen_collection']
        if pd.notna(treatment_str):  # Check if not empty
            # Split and clean treatment records
            treatments = [t.strip().upper() for t in treatment_str.split(',')]
            
            # Standardize treatment names
            treatment_map = {
                'ADT': 'ADT',
                'DOCETAXEL': 'DOCETAXEL',
                'PRRT LUTATE AND Y-TATE': 'PRRT LUTATE AND Y-TATE',
                'OCTREOTIDE': 'OCTREOTIDE',
                'ABIRATERONE': 'ABIRATERONE',
                'CABAZITAXEL': 'CABAZITAXEL',
                'ENZALUTAMIDE': 'ENZALUTAMIDE',
                'LUTETIUM PSMA': 'LUTETIUM PSMA',
                'PEMBROLIZUMAB': 'PEMBROLIZUMAB',
                'NAVELBINE': 'NAVELBINE',
                'CARBOPLATIN PLUS ETOPOSIDE': 'CARBOPLATIN PLUS ETOPOSIDE'
            }
            
            # Update treatmentDf
            for treatment in treatments:
                treatment = treatment.strip().upper()
                # Check if in mapping
                if treatment in treatment_map and treatment_map[treatment] in currentTreatment:
                    treatmentDf.loc[idx, treatment_map[treatment]] = 'Y'
                # Handle special variants
                elif treatment == 'PRRT' and 'PRRT LUTATE AND Y-TATE' in currentTreatment:
                    treatmentDf.loc[idx, 'PRRT LUTATE AND Y-TATE'] = 'Y'
                elif treatment == 'LUTETIUM' and 'LUTETIUM PSMA' in currentTreatment:
                    treatmentDf.loc[idx, 'LUTETIUM PSMA'] = 'Y'
                elif treatment == 'CARBOPLATIN' and 'CARBOPLATIN PLUS ETOPOSIDE' in currentTreatment:
                    treatmentDf.loc[idx, 'CARBOPLATIN PLUS ETOPOSIDE'] = 'Y'

   
    
    return treatmentDf


def getpdxDf(currentSamples, currentHost):
    # Ensure currentHost is a list
    if isinstance(currentHost, set):
        currentHost = list(currentHost)
    elif not isinstance(currentHost, list):
        currentHost = [currentHost]
    
    cx_l=[]
    if currentHost==['Testosterone supplemented']:
        for j in currentSamples:
            if " " in j:
                cx_l.append(j)
        currentSamples = [x for x in currentSamples if x not in cx_l]

    elif currentHost ==['Castrate']:
        for j in currentSamples:
            if " " in j:
                cx_l.append(j)
        currentSamples = cx_l
   
    sqlPdx = "SELECT p.pdx_id, p.pdx_host_type FROM pdx_details p WHERE p.pdx_id in (%s)" % (
        ','.join(['%s'] * len(currentSamples)))
    
    cur = connection.cursor()
    cur.execute(sqlPdx, currentSamples)

    names=['pdx_id','PDX Host Type'] #, p.pdx_graft_site
    rows = cur.fetchall()
    global pdxDf
    pdxDf = pd.DataFrame(rows, columns=names)
    pdxDf.set_index(['pdx_id'],inplace=True)
    pdxDf = pdxDf[pdxDf.index.isin(currentSamples)].sort_index()
   

    
    return pdxDf

#plot without expression 
def plotWithoutExpression(request):
    if 'term' in request.GET:
        #Search default is contains - "GET /pdx/searchByGene/?term=A HTTP/1.1"
        qs = Pdx.objects.filter(pdx_id__icontains=request.GET.get('term'))
        titles = list()
        for info in qs:
            titles.append(info.pdx_id)
        sorted(titles)
        return JsonResponse(titles, safe=False)

    # Initialize global data if not already loaded
    initialize_global_data()
    return render(request,'mutations/plotIndex_WO_Expression.html',{'newSampleID':json.dumps(newSampleID)})

# Plot Tool without expression -- submit button
def samplePlot(request):
    if request.method == 'POST' and 'sample_plot' in request.POST:
        # Initialize global data if not already loaded
        initialize_global_data()
        
        sampleId = request.POST.get("sampleIdSelect")
        samplefile = request.FILES.get('fileData')
        annotations = request.POST.get('annotations', '')

        if not (sampleId or samplefile):
            return render(request, 'mutations/error.html', {'notMatch': "Your search is not completed, please check your sample list or annotations"})

        # Process input sample list
        if sampleId:
            textSample = [i.strip() for i in sampleId.splitlines()]
        elif samplefile:
            file_name = samplefile.name.lower()
            if file_name.endswith(('.txt', '.csv')):
                textSample = pd.read_csv(samplefile, header=None).iloc[:, 0].tolist()
            elif file_name.endswith('.xlsx'):
                textSample = pd.read_excel(samplefile, header=None).iloc[:, 0].tolist()
            else:
                return render(request, 'mutations/error.html', {'notMatch': "File must be .txt, .csv, or .xlsx. Please try again."})

        if not textSample:
            return render(request, 'mutations/error.html', {'notMatch': "Your search is not completed, please check your sample list"})

        # Initialize reference lists
        currentMarkers = ['AR', 'PSA', 'PSMA', 'NE', 'ERG']
        currentTreatment = [
            'ADT', 'DOCETAXEL', 'PRRT LUTATE AND Y-TATE', 'OCTREOTIDE',
            'ABIRATERONE', 'CABAZITAXEL', 'ENZALUTAMIDE', 'LUTETIUM PSMA',
            'PEMBROLIZUMAB', 'NAVELBINE', 'CARBOPLATIN PLUS ETOPOSIDE'
        ]
        currentHost = ['Testosterone supplemented', 'Castrate']

        # Filter valid and invalid samples
        currentSamples = []
        notMatchSample = []

        for sample in textSample:
            pdx_info = Pdx.objects.filter(pdx_id__iexact=sample)
            if pdx_info.exists():
                currentSamples.extend(pdx_info.values_list('pdx_id', flat=True))
            else:
                notMatchSample.append(sample)

        currentSamples = list(dict.fromkeys(currentSamples))  # Remove duplicates

        # Check if there are any valid samples
        if len(currentSamples) == 0:
            sample_input = convertListToString(textSample)
            info = f'Sample {sample_input} not found, please return'
            return render(request, 'mutations/error.html', {'notMatch': info})

        # Determine addable items
        global addableSamples, addableMarkers, addableTreatment, addableHostType
        addableSamples = [x for x in allSamplesPdx if x not in currentSamples]
        addableMarkers = [x for x in allMarkers if x not in currentMarkers]
        addableTreatment = [x for x in allTreatment if x not in currentTreatment]
        addableHostType = [x for x in allHost if x not in currentHost]

        # Format error messages similar to plot function
        notMatch = ''
        if len(notMatchSample) != 0:
            notMatchSample = convertListToString(notMatchSample)
            notMatch = ('Sample Not Found: ' + notMatchSample)

        # Generate heatmap if samples exist and annotation is not "noAr"
        if currentSamples and annotations != "noAr":
            src, updatedTreatment = sampleHeatmap(currentSamples, annotations, currentHost, currentMarkers, currentTreatment)
            context = {
                'plot': src, 'notMatch': notMatch,
                'currentSamples': currentSamples, 'addableSamples': addableSamples,
                'currentMarkers': currentMarkers, 'addableMarkers': addableMarkers,
                'annotations': annotations, 'currentHost': currentHost,
                'addableTreatment': addableTreatment, 'currentTreatment': updatedTreatment,
                'addableHostType': addableHostType
            }
            return render(request, 'mutations/plot_WO_Expression.html', context)

        return render(request, 'mutations/error.html', {'notMatch': "Your search is not completed, please check your sample list or annotations"})

    return render(request, 'mutations/error.html', {'notMatch': "Your search is not completed, please check your sample list or annotations"})

        
# Plot heatmap data without expression
def sampleHeatmap(currentSamples, annotations, currentHost, currentMarkers, currentTreatment):
    # Ensure consistent sample order
    currentSamples = sorted(currentSamples)
    
    # Get data and unify index
    arDf = getarDf(currentSamples, currentMarkers)
    treatmentDf = getclinicalDf(currentSamples, currentTreatment)
    pdxDf = getpdxDf(currentSamples, currentHost)
    
    # Ensure all DataFrames use the same index order
    arDf = arDf.reindex(currentSamples)
    treatmentDf = treatmentDf.reindex(currentSamples)
    pdxDf = pdxDf.reindex(currentSamples)
    
    # Store original values for hovertemplate
    arDfstr_list = arDf.values.tolist()
    pdxDfstr_list = pdxDf.values.tolist()
    treatmentDf_str = treatmentDf.values.tolist()
    
    # Define unified color mapping - Y/N use new colors, host types keep original colors
    COLOR_MAP = {
        "Y": 1.0,  # Maximum value for Y/N
        "N": 0.0,  # Minimum value for Y/N
        "Testosterone supplemented": 1.0,  # Keep original for host types
        "Castrate": 0.0  # Keep original for host types
    }
     
    # Apply color mapping for visualization
    arDf = arDf.replace(COLOR_MAP).infer_objects(copy=False)
    pdxDf = pdxDf.replace(COLOR_MAP).infer_objects(copy=False)
    treatmentDf = treatmentDf.replace(COLOR_MAP).infer_objects(copy=False)
    
    # Create heatmap data with original values for hovertemplate
    data_markers = go.Heatmap(
        z=arDf.values.tolist(),  # Color values
        x=arDf.columns.tolist(),  # Column names
        y=arDf.index,  # Sample IDs
        text=arDfstr_list,  # Original values for hover
        hovertemplate='Sample Name: %{y}<br>%{x}: %{text}',
        #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
        colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # green & red changed to color blind friendly blue & vermillion/Orange
        zmin=0,  # Fix the range to match the colorscale
        zmax=1,  
        name='',
        xgap=2,
        ygap=2,
        showscale=True,
        colorbar=dict(
            title='Value',
            tickmode='array',
            tickvals=[0, 1],
            ticktext=['N', 'Y'],
            len=0.5,
            y=0.5,
            x=1.02,
            bordercolor='black',
            borderwidth=1
        )
    )
    
    data_host = go.Heatmap(
        z=pdxDf.values.tolist(),
        x=pdxDf.columns.tolist(),
        y=pdxDf.index.tolist(),
        text=pdxDfstr_list,
        hovertemplate='Sample Name: %{y}<br>%{x}: %{text}',
        colorscale=[[0, "#00224E"], [1, "#FEE838"]],  # Keep original host type colors
        zmin=0,  # Fix the range to match the colorscale
        zmax=1,  
        name='',
        xgap=2,
        ygap=2
    )
    
    data_treat = go.Heatmap(
        z=treatmentDf.values.tolist(),
        x=[TREATMENT_DISPLAY_NAMES.get(col, col) for col in treatmentDf.columns.tolist()],# Use display names
        y=treatmentDf.index.tolist(),
        text=treatmentDf_str,
        hovertemplate='Sample Name: %{y}<br>%{x}: %{text}',
        #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
        colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # green & red changed to color blind friendly blue & vermillion/Orange
        zmin=0,  # Fix the range to match the colorscale
        zmax=1,
        name='',
        xgap=2,
        ygap=2
    )
    
    div = plotHeatmapSample(data_markers, data_host, data_treat, annotations, currentSamples)
    return div, currentTreatment

def _add_yn_legend(fig,x_pos= 1.05, y_start= 0.9):
    """Add Y/N legend annotations to the figure."""
    fig.add_annotation(
        x=x_pos, y=y_start,
        xref="paper", yref="paper",
        text="Annotation",
        showarrow=False,
        font=dict(size=12, color="black"),
        bgcolor="rgba(255, 255, 255, 0.8)",
        bordercolor="black",
        borderwidth=1,
        borderpad=4,
        align="left",
        xanchor="left",  # ← Align box left
        width=80
    )
    fig.add_annotation(
        x=x_pos, y=y_start-0.05,
        xref="paper", yref="paper",
        text="Y",
        showarrow=False,
        font=dict(size=12, color="black"),
        #bgcolor="#FF0100",  # New Y color
        bgcolor="#D55E00",  # changed to vermillion/Orange
        bordercolor="black",
        borderwidth=1,
        borderpad=4,
        align="left",
        xanchor="left",  # ← Align box left
        width=80
    )
    fig.add_annotation(
        x=x_pos, y=y_start-0.1,
        xref="paper", yref="paper",
        text="N",
        showarrow=False,
        font=dict(size=12, color="white"),
        #bgcolor="#008001",  # New N color
        bgcolor="#0072B2",  # changed blue
        bordercolor="black",
        borderwidth=1,
        borderpad=4,
        align="left",
        xanchor="left",  # ← Align box left
        width=80
    )

def _add_host_type_legend(fig,x_pos= 1.05, y_start= 0.9):
    y_start= 0.6
    """Add host type legend annotations to the figure."""
    fig.add_annotation(
        x=x_pos, y=y_start,
        xref="paper", yref="paper",
        text="Host Types",
        showarrow=False,
        font=dict(size=12, color="black"),
        bgcolor="rgba(255, 255, 255, 0.8)",
        bordercolor="black",
        borderwidth=1,
        borderpad=4,
        align="left",
        xanchor="left",  # ← Align box left
        width=180
    )
    fig.add_annotation(
        x=x_pos, y=y_start-0.05,
        xref="paper", yref="paper",
        text="Testosterone supplemented",
        showarrow=False,
        font=dict(size=12, color="black"),
        bgcolor="#FEE838",
        bordercolor="black",
        borderwidth=1,
        borderpad=4,
        align="left",
        xanchor="left",  # ← Align box left
        width=180
    )
    fig.add_annotation(
        x=x_pos, y=y_start-0.1,
        xref="paper", yref="paper",
        text="Castrate",
        showarrow=False,
        font=dict(size=12, color="white"),
        bgcolor="#00224E",
        bordercolor="black",
        borderwidth=1,
        borderpad=4,
        align="left",
        xanchor="left",  # ← Align box left
        width=180
    )

def _add_legend(fig, value1 = 'Y', value2 = 'N'):
    """Add Y/N legend to the figure."""
    # Add legend for Y/N values
    fig.add_trace(go.Scatter(
        x=[None], y=[None],
        mode='markers',
        #marker=dict(size=15, color='#FF0100', symbol='square'),  # New Y color
        marker=dict(size=15, color='#D55E00', symbol='square'),  # changed to vermillion/orange
        name=value1,
        showlegend=True,
        hoverinfo='skip'
    ))
    fig.add_trace(go.Scatter(
        x=[None], y=[None],
        mode='markers',
        #marker=dict(size=15, color='#008001', symbol='square'),  # New N color
        marker=dict(size=15, color='#0072B2', symbol='square'),  # changed to Blue
        name=value2,
        showlegend=True,
        hoverinfo='skip'
    ))
    
    # Update legend position and style
    fig.update_layout(
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=1.02,
            bgcolor="rgba(255, 255, 255, 0.8)",
            bordercolor="Black",
            borderwidth=1,
            font=dict(size=12)
        )
    )

  
# Plot heatmap without expression
def plotHeatmapSample(data_markers,data_host,data_treat,annotations,currentSamples):
    fig=go.Figure()
    if annotations=='withMarkers':
        fig.add_trace(data_markers) 
        fig.update_xaxes(title_text="Biomarkers")
        fig.update_layout(title='Display Biomarkers')
        _add_legend(fig)
        

    elif annotations=='withHostType':
        fig.add_trace(data_host)
        fig.update_layout(title='Display Host Types')
        _add_legend(fig, "Testosterone supplemented", "Castrate")
        

    elif annotations=='withTreatment':
        fig.add_trace(data_treat)
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection",tickmode='linear',tickangle=45, autorange=True)
        fig.update_layout(title='Display Treatment Prior to Specimen Collection')
        _add_legend(fig, "Y", "N")
        
  
    elif annotations =="withMarkersHost":
        fig = make_subplots(1, 2, column_widths=[0.6,0.4], shared_yaxes=True,horizontal_spacing=0.02)
        fig.add_trace(data_markers, row=1, col=1) 
        fig.add_trace(data_host, row=1, col=2)
        fig.data[1].showscale = False
        fig.update_xaxes(title_text="Biomarkers", row=1, col=2)
        fig.update_layout(title='Display Biomarkers and Host Types')
        
        _add_yn_legend(fig)
        _add_host_type_legend(fig)
        
        # Update layout to add margin for annotations
        fig.update_layout(
            margin=dict(r=250),  # Increased right margin to accommodate annotations
            width=1000  # Set a fixed width for the entire figure
        )
        
    elif annotations=="withHostTreat":
        fig = make_subplots(1, 2, column_widths=[0.6,0.6], shared_yaxes=True,horizontal_spacing=0.02)
        fig.add_trace(data_treat, row=1, col=1)    
        fig.add_trace(data_host, row=1, col=2)
        fig.data[1].showscale = False
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection", row=1, col=1,tickmode='linear', autorange=True)
        fig.update_layout(title='Display Host Types and Treatment Prior to Specimen Collection')
        
        _add_yn_legend(fig)
        _add_host_type_legend(fig)
        
        # Update layout to add margin for annotations
        fig.update_layout(
            margin=dict(r=250),  # Increased right margin to accommodate annotations
            width=1000  # Set a fixed width for the entire figure
        )
    elif annotations =="withMarkersTreat":
        fig = make_subplots(1, 2, column_widths=[0.6,0.6], shared_yaxes=True,horizontal_spacing=0.02)
        fig.add_trace(data_treat, row=1, col=1)
        fig.add_trace(data_markers, row=1, col=2)
        fig.data[1].showscale = False
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection", row=1, col=1,tickmode='linear', autorange=True)
        fig.update_xaxes(title_text="Biomarkers", row=1, col=2)
        fig.update_layout(title='Display Biomarkers and Treatment Prior to Specimen Collection')
        
        _add_yn_legend(fig)
        
        # Update layout to add margin for annotations
        fig.update_layout(
            margin=dict(r=250),  # Increased right margin to accommodate annotations
            width=1000  # Set a fixed width for the entire figure
        )
        
    elif annotations=="withHostTreat":
        fig = make_subplots(1, 2, column_widths=[0.6,0.6], shared_yaxes=True,horizontal_spacing=0.02)
        fig.add_trace(data_treat, row=1, col=1)    
        fig.add_trace(data_host, row=1, col=2)
        fig.data[1].showscale = False
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection", row=1, col=1,tickmode='linear', autorange=True)
        fig.update_layout(title='Display Host Types and Treatment Prior to Specimen Collection')
        
        _add_yn_legend(fig)
        _add_host_type_legend(fig)
        
        # Update layout to add margin for annotations
        fig.update_layout(
            margin=dict(r=250),  # Increased right margin to accommodate annotations
            width=1000  # Set a fixed width for the entire figure
        )
    
    elif annotations=="all":
        fig = make_subplots(1, 3, column_widths=[0.4,0.2,0.4], shared_yaxes=True,horizontal_spacing=0.02)
        fig.add_trace(data_treat, row=1, col=1) 
        fig.add_trace(data_host, row=1,col= 2)
       
        fig.add_trace(data_markers, row=1,col= 3)
        fig.data[1].showscale = False
        fig.data[2].showscale = False
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection", row=1, col=1,tickmode='linear', autorange=True)
        fig.update_xaxes(title_text="Biomarkers", row=1, col=3)
        fig.update_layout(title='Display all annotations')
        
        _add_yn_legend(fig)
        _add_host_type_legend(fig)
        
        # Update layout to add margin for annotations
        fig.update_layout(
            margin=dict(r=250),  # Increased right margin to accommodate annotations
            width=1000  # Set a fixed width for the entire figure
        )
        
    fig.update_layout(height=900,autosize=True,)
    fig.update_layout(xaxis=dict(tickmode='linear',tickangle=45, autorange=True,),yaxis=dict(title_text="Sample ID", title_standoff=25,autorange=True),yaxis_nticks=len(currentSamples))
    #Hiding the colorscale of AR types
    fig.data[0].showscale = False
    
    div = opy.plot(fig, auto_open=False, output_type='div', filename=f"heatmap_wo_expression_{annotations}")
    return div


def removeSampleFromPlotWO(request):
    if request.method == 'POST':
        # Initialize global data if not already loaded
        initialize_global_data()
        
        ar = request.POST.get('ar')
        json_data = request.POST.get('jsonData') 
        data ={}
        if json_data:
            data = json.loads(json_data)
        currentSamples = data.get('currentSamples',[])
        currentMarkers = data.get('currentMarkers',[])
        currentTreatment= data.get('currentTreatment',[])
        currentHost = data.get('currentHost',[])
        notMatch=""
       
        # Sample From
        rmSample = request.POST.get('removeSample')
        addSample = request.POST.get('addSample')
        
        # Initialize sample error message
        sampleError = ""
        
        if rmSample:
            if rmSample in currentSamples:
                currentSamples.remove(rmSample)
            else:
                sampleError = f"Sample '{rmSample}' is not included in the current plot."
        if addSample:
            if (addSample in allSamplesPdx) and (addSample not in currentSamples):
                currentSamples.append(addSample)
            elif addSample not in allSamplesPdx:
                sampleError = f"Sample '{addSample}' is not present in the data."
            else:
                sampleError = f"Sample '{addSample}' is already included in the current plot." 
        rmSampleList = [x for x in currentSamples if x not in allSamples] + [x for x in allSamples if x not in currentSamples]
        addableSamples = [x for x in allSamplesPdx if x not in currentSamples]
        
        # Marker form
        rmMarkers= request.POST.get("removeMarkers")
        if rmMarkers:
            if rmMarkers in currentMarkers:
                currentMarkers.remove(rmMarkers)    
        addMarkers= request.POST.get("addMarkers")
        if addMarkers:
            if addMarkers not in currentMarkers:
                currentMarkers.append(addMarkers)  
        rmMarkersList = [x for x in currentMarkers if x not in allMarkers] + [x for x in allMarkers if x not in currentMarkers]
        addableMarkers = [x for x in allMarkers if x not in currentMarkers] 
        
        # Treatment form
        rmTreatment = request.POST.get('removeTreatment')
        addTreatment = request.POST.get('addTreatment')
        if rmTreatment:
            if rmTreatment in currentTreatment:
                currentTreatment.remove(rmTreatment)
        if addTreatment:
            if addTreatment not in currentTreatment:
                currentTreatment.append(addTreatment)
        rmTreatmentList = [x for x in currentTreatment if x not in allTreatment] + [x for x in allTreatment if x not in currentTreatment]
        addableTreatment= [x for x in allTreatment if x not in currentTreatment]  
        
         # Host type
        removeHost = request.POST.get('removeHost')
        addHost = request.POST.get('addHost')
        if removeHost:
           currentHost.remove(removeHost)
        if addHost:
            currentHost.append(addHost)
        rmHostType = [x for x in currentHost if x not in allHost] + [x for x in allHost if x not in currentHost]
        addableHostType = [x for x in allHost if x not in currentHost] 
        
        # subplot
        changeAr = request.POST.get('changeGroupBy')
        if changeAr != 'noAr':
            ar = changeAr
        if len(currentSamples) !=0:
            src, currentTreatment=sampleHeatmap(currentSamples,ar,currentHost,currentMarkers,currentTreatment)
            context = {'plot': src,'currentSamples':currentSamples, 'allSamples':allSamplesPdx,
                            'currentMarkers':currentMarkers,'addableMarkers':addableMarkers,'annotations':ar,
                            'addableSamples':addableSamples,'currentHost':currentHost,
                        'addableTreatment':addableTreatment,'currentTreatment':currentTreatment,'currentHost':currentHost,'addableHostType':addableHostType,'rmHostType':rmHostType,'rmTreatmentList':rmTreatmentList,'rmMarkersList':rmMarkersList,'rmSampleList':rmSampleList,'notMatch':notMatch,'sampleError':sampleError}
            
            return render(request, 'mutations/plot_WO_Expression.html', context)
        else: 
            info = "No Sample IDs!"
            return render(request, 'mutations/plot_WO_Expression.html', {'noGene': info})
    
        # except:
        #     info = "Please check again and return "
        #     return render(request, 'error.html', {'noGene': info})

#plot with Expression 
def plotIndex(request):
    """
    View function for home page of site.
    TODO: "auto fill gene name for each line instead of first line" 
    """
    # Initialize global data if not already loaded
    initialize_global_data()
    return render(
        request,
        'mutations/plotIndex.html',
        {'searchGeneNames': json.dumps(newGeneNames),
        'newSampleID':json.dumps(newSampleID),
        'allSamples':json.dumps(allSamples),
        'errorSampleFile': ''}
    )           

#Plot Tool with expression Index - submit button
#Plot Tool with expression Index - submit button
def plot(request):
    # try: 
        # Initialize global data if not already loaded
        initialize_global_data()
        if request.method == 'GET':
            # Return plot index page for GET requests
            return render(
                request,
                'mutations/plotIndex.html',
                {'searchGeneNames': json.dumps(newGeneNames),
                'newSampleID':json.dumps(newSampleID),
                'allSamples':json.dumps(allSamples),
                'errorSampleFile': ''}
            )
        if request.method == 'POST':
            if 'plot' in request.POST:
                query = request.POST.get('plotQ')
                
                file = request.FILES.get('fileData')
                defaultGene = request.POST.get('defaultGene')
                sampleIdSelect=request.POST.get("sampleIdSelect")
                sampleFile = request.FILES.get('sampleFileData')
                plotType = request.POST.get('plotType')
                ar = request.POST['annotations']

                if query or file or defaultGene=='defaultGene': 
                    # Validate gene list line limit first (before processing samples)
                    if query:
                        query_lines = query.splitlines()
                        # Check line limit (< 500 lines)
                        non_empty_lines = [line.strip() for line in query_lines if line.strip()]
                        if len(non_empty_lines) >= 500:
                            info = 'Gene list must be less than 500 lines. Please reduce the number of lines.'
                            return render(request, 'mutations/error.html', {'notMatch': info})
                    
                    geneList = list()
                    notMatchGenes = list()
                    notMatchSample = list()

                    # Find currentSamples
                    # Initialize currentSamples to handle case where no sample input is provided
                    currentSamples = []
                    if (sampleIdSelect == '' or sampleIdSelect is None) and not sampleFile:
                        currentSamples = allSamples  # total sample list with expression value
                    else:
                        # Process sample input from textarea or file
                        if sampleIdSelect:
                            currentSamples, notMatchSample = getSplit(sampleIdSelect)
                        elif sampleFile:
                            # Process sample file upload
                            file_name = sampleFile.name.lower()
                            if file_name.endswith(('.txt', '.csv')):
                                textSample = pd.read_csv(sampleFile, header=None).iloc[:, 0].tolist()
                            elif file_name.endswith('.xlsx'):
                                textSample = pd.read_excel(sampleFile, header=None).iloc[:, 0].tolist()
                            else:
                                return render(request, 'mutations/error.html', {'notMatch': "Sample file must be .txt, .csv, or .xlsx. Please try again."})
                            
                            # Filter valid and invalid samples
                            currentSamples = []
                            for sample in textSample:
                                sample = sample.strip()
                                if sample in allSamples:
                                    currentSamples.append(sample)
                                else:
                                    notMatchSample.append(sample)
                    if len(currentSamples) == 0:
                        # Get the input sample list
                        if sampleIdSelect:
                            sample_input = sampleIdSelect.strip()
                        elif sampleFile:
                            sample_input = convertListToString(textSample)
                        else:
                            sample_input = ''
                        info = f'Sample {sample_input} not found, please return'
                        return render(request, 'mutations/error.html', {'notMatch': info})
                    # If currentSamples is null, render error page 
                    addableSamples=list(set(allSamples)-set(currentSamples))
                    
                    # Find current gene list 
                    if query:
                         #If users type gene names by themselves
                        query = query.splitlines()
                        text = list()
                        for i in query:
                            i = i.strip()
                            text.append(i) 
                    elif file:
                        #If users upload a file
                        if file.name.endswith('.txt') or file.name.endswith('.csv'):
                            text = pd.read_csv(file, header=None)
                            text = text.iloc[:, 0]
                        elif file.name.endswith('.xlsx'):
                            text = pd.read_excel(file, header=None)
                            text = text.iloc[:, 0]
                        else:
                            info = 'File is not .txt, .csv or .xlsx type, please return.'
                            return render(request, 'mutations/error.html', {'notMatch': info})
                    elif defaultGene:
                        text=["AR", "TP53", "RB1", "ASCL1","KLK2","KLK3","CHGA","SYP",
                        "FOLH1","MYC","CHD7","EZH2","PTEN","CDH1","PIK3CB","BRAF","BRCA2",
                        "SPOP","AKT1","ATM","FOXA1","APC", "PIK3CA","CDK12"]
                    #Processing typed gene or uploaded file. Both of them are called text.
                    for i in text:
                        # Check whether the gene is in newGeneNames
                        if i in newGeneNames:
                            geneList.append(i)
                        else:
                            notMatchGenes.append(i)
                    # Find all other variables
                    currentMarkers = ['AR','PSA','PSMA','NE','ERG']
                    currentTreatment=[
                        'ADT', 'DOCETAXEL', 'PRRT LUTATE AND Y-TATE', 'OCTREOTIDE',
                        'ABIRATERONE', 'CABAZITAXEL', 'ENZALUTAMIDE', 'LUTETIUM PSMA',
                        'PEMBROLIZUMAB', 'NAVELBINE', 'CARBOPLATIN PLUS ETOPOSIDE'
                    ]
                    currentHost=['Testosterone supplemented','Castrate']
                    addableMarkers=list(set(allMarkers)-set(currentMarkers))
                    addableTreatment=list(set(allTreatment)-set(currentTreatment))
                    
                    if len(geneList) != 0:
                        #TODO: seperate function 
                        if plotType == 'heatmapT':
                            if ar == 'noAr':
                                src = heatmap(geneList, currentSamples)
                            elif ar =="withMarkers":
                                src = heatmapAr(geneList, currentSamples, ar,currentMarkers)
                            elif ar =="withHostType":
                                src= heatmapHost(geneList,currentSamples, ar,currentHost)
                            elif ar== "withTreatment":   
                                src,currentTreatment = heatmapTreat(geneList, currentSamples, ar, currentTreatment)
                            else:
                                src = heatmapAll(geneList, currentSamples, ar,currentHost,currentMarkers,currentTreatment)
                        else:  
                            src = boxplot(geneList, sample_gene_df,currentSamples)
                        
                        notMatch = ''
                        noGene = ''
                        if len(notMatchGenes) != 0:
                            #convertListToString is a function to convert a list to a string
                            notMatchGenes = convertListToString(notMatchGenes)
                            noGene += ('Genes Not Found: ' + notMatchGenes + '\n\r' )
                        
                        if len(notMatchSample) !=0:
                            notMatchSample=convertListToString(notMatchSample)
                            notMatch += ('Sample Not Found: ' + notMatchSample)
                            
                        searchGeneNames =  [x for x in newGeneNames if x not in geneList]
                        context = {'noGene':noGene,'notMatch': notMatch, 'plot': src, 'geneList': json.dumps(geneList),
                        'searchGeneNames': searchGeneNames,'currentSamples':json.dumps(allSamples),
                        'plotType':plotType,
                        'currentMarkers':currentMarkers,'addableMarkers':addableMarkers,
                        'annotations':ar,'currentHost':currentHost,
                        'addableTreatment':addableTreatment,'currentTreatment':currentTreatment}
                       
                        return render(request, 'mutations/plot.html', context)
                    else:
                        # Get gene input for error message
                        if notMatchGenes:
                            gene_input = convertListToString(notMatchGenes)
                        else:
                            # Convert text to string if available
                            if isinstance(text, list):
                                gene_input = convertListToString(text)
                            elif hasattr(text, 'tolist'):
                                gene_input = convertListToString(text.tolist())
                            else:
                                gene_input = str(text) if text else 'your input'
                        info = f'No expression data for gene {gene_input}, please return.'
                        return render(request, 'mutations/error.html', {'notMatch': info})
                
                # No gene input, only box plot available    
                elif sampleIdSelect:
                   
                    if plotType == 'heatmapT':
                        info ="Your heatmap search is incompleted, please plot boxplot or add gene names!"
                        return render(request, 'mutations/error.html', {'notMatch': info})
                    else:
                        if sampleIdSelect=='':
                            currentSamples=allSamples
                        else:
                            currentSamples,notMatchSample = getSplit(sampleIdSelect)
                        if len(currentSamples) == 0:
                            sample_input = sampleIdSelect.strip() if sampleIdSelect else ''
                            info = f'Sample {sample_input} not found, please return'
                            return render(request, 'mutations/error.html', {'notMatch': info})
                        # If currentSamples is null, render error page 
                        addableSamples = list(set(allSamples)-set(currentSamples))
                        
                        src=getPdxExpressionSub(currentSamples)
                        if len(notMatchSample) !=0:
                            notMatchSample=convertListToString(notMatchSample)
                            notMatch = ('Sample Not Found: ' + notMatchSample)
                            
                        context={'plot': src,'annotations':ar,'plotType':plotType,
                        "currentSamples":currentSamples,"addableSamples":addableSamples,
                        'notMatch':notMatch}
                        return render(request, 'mutations/plot_box.html', context)
                else:
                    info ="Your search is not completed, please return!"
                    return render(request, 'mutations/error.html', {'notMatch': info})


#Request is plotting boxplot. Initial processing data.
def boxplot(gList,sample_gene_df_param,currentSamples):
    # Initialize global data if not already loaded
    initialize_global_data()
    
    global box_df, sample_gene_df
    box_df= pd.DataFrame(currentSamples,columns=['sample_name'])
    box_df.set_index(['sample_name'],inplace=True)
    
    # Use the global sample_gene_df instead of re-reading
    working_df = sample_gene_df.copy()
    working_df.set_index(['sample_name'],inplace=True)
    
    for gene in gList:
        box_df[gene] = working_df[working_df.index.isin(currentSamples)][gene]
   
    div = plotBoxplot(box_df)
    return div
#Plotting boxplot

def plotBoxplot(df):
    figure = go.Figure()
    for j in df.columns.tolist():
        figure.add_trace(go.Box(y=df[j], name=str(j)))
    
    figure.update_layout(xaxis=dict(title_text="Gene Name", title_font={"size": 17}, title_standoff=25),
                            yaxis=dict(title_text="Expression values (in Counts per Million)", title_standoff=25),
                            hoverlabel=dict(align='left'))
   
    div = opy.plot(figure, auto_open=False, output_type='div',filename=f"gene_expression_boxplot_{len(df.columns)}genes")
    return div

#Request is plotting heatmap. Initial selecting and processing data.
#geneList (client input), sample_gene_df(expression dataframe)
def heatmap(gList, currentSamples):
    # Initialize global data if not already loaded
    initialize_global_data()

    heatmap_df= pd.DataFrame(currentSamples,columns=['sample_name'])
    heatmap_df.set_index(['sample_name'],inplace=True)
    
    # Use the global sample_gene_df instead of re-reading
    global sample_gene_df
    working_df = sample_gene_df.copy()
    working_df.set_index(['sample_name'],inplace=True)
    
    for gene in gList:
        heatmap_df[gene] = working_df[working_df.index.isin(currentSamples)][gene]
     
    div = plotHeatmapNoAr(heatmap_df,currentSamples)
    return div

#Plotting heatmap without AR and sample types.
def plotHeatmapNoAr(samplesDf,currentSamples):
    fig = go.Figure()
    
    fig.add_trace(go.Heatmap(
        z=samplesDf.values.tolist(),
        x=samplesDf.columns.tolist(),
        y=samplesDf.index.tolist(),
        name='',
        colorscale=[[0.0, "rgb(49,54,149)"],
                    [0.1111111111111111, "rgb(69,117,180)"],
                    [0.2222222222222222, "rgb(116,173,209)"],
                    [0.3333333333333333, "rgb(171,217,233)"],
                    [0.4444444444444444, "rgb(224,243,248)"],
                    [0.5555555555555556, "rgb(254,224,144)"],
                    [0.6666666666666666, "rgb(253,174,97)"],
                    [0.7777777777777778, "rgb(244,109,67)"],
                    [0.8888888888888888, "rgb(215,48,39)"],
                    [1.0, "rgb(165,0,38)"]],
        colorbar=dict(title='Counts per Million'),
        hovertemplate='Gene Name: %{y} <br>Sample Name: %{x}<br>Gene Expression Value: %{z:.3f}<extra></extra>'))#added by SK 
    
    fig.update_layout(
        title="Display Gene Expression ",
        autosize=True,
        height=780,
        paper_bgcolor='white',  
        plot_bgcolor='white',# background color of heatmap
        hovermode='x unified',
        xaxis=dict(tickmode='linear',tickangle=45),
        yaxis = dict(tickmode='linear',scaleanchor = 'x'),
        yaxis_nticks=len(currentSamples),
        ) 
    fig = adjustHeatmapLayout(samplesDf, fig) 
    div = opy.plot(fig, auto_open=False, output_type='div', filename="heatmap_expression_only")
    return div

def heatmapAll (gList, currentSamples, ar,currentHost,currentMarkers,currentTreatment):
    pdxDf=getpdxDf(currentSamples,currentHost)
    currentSamples=pdxDf.index.tolist()
    heatmap_df=getexpressionDf(currentSamples,gList)
    arDf=getarDf(currentSamples,currentMarkers)
    treatmentDf=getclinicalDf(currentSamples, currentTreatment)
    
    # Find the intersection of samples that exist in ALL DataFrames
    # This ensures we only show samples that have data in all relevant DataFrames
    # Use set intersection for efficiency
    all_indices = set(heatmap_df.index) & set(arDf.index) & set(treatmentDf.index)
    if pdxDf is not None and len(pdxDf) > 0:
        all_indices &= set(pdxDf.index)
    
    # Convert to sorted list for consistent ordering (single conversion)
    aligned_samples = sorted(all_indices) if all_indices else sorted(currentSamples)
    
    # Reindex all DataFrames to match the same sample order in one pass
    heatmap_df = heatmap_df.reindex(aligned_samples)
    arDf = arDf.reindex(aligned_samples)
    if pdxDf is not None and len(pdxDf) > 0:
        pdxDf = pdxDf.reindex(aligned_samples)
    treatmentDf = treatmentDf.reindex(aligned_samples)
    
    div = plotHeatmapAll(heatmap_df,arDf,pdxDf,treatmentDf,ar,aligned_samples)
    
    return div

# plot with expressions
def plotHeatmapAll(heatmap_df, arDf, pdxDf, treatmentDf, ar, currentSamples):
    # Process marker data for visualization
    arDfstr_list = arDf.values.tolist()
    arDf = arDf.replace({"Y": 1, "N": 0}).infer_objects(copy=False)

    # Process host type data for visualization
    pdxDfstr_list = pdxDf.values.tolist()
    pdxDf["PDX Host Type"] = pdxDf["PDX Host Type"].replace({"Testosterone supplemented": 1, "Castrate": 0}).infer_objects(copy=False)
    
    # Process treatment data for visualization
    treatmentDf_str = treatmentDf.values.tolist()
    treatmentDf = treatmentDf.replace({"Y": 1, "N": 0}).infer_objects(copy=False)
    
    # Create subplots based on annotation type
    if ar == "withMarkersHost":
        # Create subplot with gene expression, host type, and biomarkers
        fig = make_subplots(1, 3, column_widths=[1.5, 0.2, 0.2], shared_yaxes=True, horizontal_spacing=0.02)
        
        # Add biomarkers heatmap
        fig.add_trace(go.Heatmap(
            z=arDf.values.tolist(),
            x=arDf.columns.tolist(),
            y=arDf.index.tolist(),
            text=arDfstr_list,
            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
            #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
            colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # changed to blue & vermillion/orange
            zmin=0,  # Fix the range to match the colorscale
            zmax=1,
            name='',
            xgap=2,
            ygap=2
        ), row=1, col=3)
        
        # Add host type heatmap
        fig.add_trace(go.Heatmap(
            z=pdxDf.values.tolist(),
            x=pdxDf.columns.tolist(),
            y=pdxDf.index.tolist(),
            text=pdxDfstr_list,
            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
            colorscale=[[0, "#00224E"], [1, "#FEE838"]],  # Keep original host type colors
            zmin=0,  # Fix the range to match the colorscale
            zmax=1,
            name='',
            xgap=2,
            ygap=2
        ), row=1, col=2)
        
        # Add gene expression heatmap
        fig.add_trace(go.Heatmap(
            z=heatmap_df.values.tolist(),
            x=heatmap_df.columns.tolist(),
            y=heatmap_df.index.tolist(),
            hovertemplate='Gene Name: %{x} <br>Sample Name: %{y}<br>Gene Expression Value: %{z:.3f}<extra></extra>',
            colorscale=[[0.0, "rgb(49,54,149)"],
                       [0.1111111111111111, "rgb(69,117,180)"],
                       [0.2222222222222222, "rgb(116,173,209)"],
                       [0.3333333333333333, "rgb(171,217,233)"],
                       [0.4444444444444444, "rgb(224,243,248)"],
                       [0.5555555555555556, "rgb(254,224,144)"],
                       [0.6666666666666666, "rgb(253,174,97)"],
                       [0.7777777777777778, "rgb(244,109,67)"],
                       [0.8888888888888888, "rgb(215,48,39)"],
                       [1.0, "rgb(165,0,38)"]],
            colorbar=dict(title='Counts per Million'),
            name='',
            xgap=2,
            ygap=2
        ), row=1, col=1)
        # Add legend for Y/N values and host types
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#FF0100', symbol='square'),  # New Y color
            marker=dict(size=20, color='#D55E00', symbol='square'),  # changed to vermillion/orange
            name='Y',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#008001', symbol='square'),  # New N color
            marker=dict(size=20, color='#0072B2', symbol='square'),  # changed to blue
            name='N',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=20, color='#FEE838', symbol='square'),  # Keep original host type color
            name='Testosterone supplemented',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=20, color='#00224E', symbol='square'),  # Keep original host type color
            name='Castrate',
            showlegend=True
        ))
        # Update legend position and style
        fig.update_layout(
            legend=dict(
                yanchor="top",
                y=1.16,
                xanchor="left",
                x=1.02,
                bgcolor="rgba(255, 255, 255, 0.8)",
                bordercolor="Black",
                borderwidth=1
            )
        )
        # Update axis labels and title
        fig.update_xaxes(title_text="Gene Expression ", row=1, col=1)
        fig.update_xaxes(title_text="Biomarkers", row=1, col=3)
        fig.update_layout(title='Gene Expression profile with Biomarkers')
    elif ar =="withMarkersTreat":
        fig = make_subplots(1, 3, column_widths=[1.3,0.3, 0.2], shared_yaxes=True,horizontal_spacing=0.02)
        # Add gene expression heatmap FIRST to set the y-axis order
        fig.add_trace(go.Heatmap(
                            z=heatmap_df.values.tolist(),
                            x=heatmap_df.columns.tolist(),
                            y=heatmap_df.index.tolist(),
                            hovertemplate='Gene Name: %{x} <br>Sample Name: %{y}<br>Gene Expression Value: %{z:.3f}<extra></extra>',
                            #Setting the heatmap color
                            colorscale=[[0.0, "rgb(49,54,149)"],
                                        [0.1111111111111111, "rgb(69,117,180)"],
                                        [0.2222222222222222, "rgb(116,173,209)"],
                                        [0.3333333333333333, "rgb(171,217,233)"],
                                        [0.4444444444444444, "rgb(224,243,248)"],
                                        [0.5555555555555556, "rgb(254,224,144)"],
                                        [0.6666666666666666, "rgb(253,174,97)"],
                                        [0.7777777777777778, "rgb(244,109,67)"],
                                        [0.8888888888888888, "rgb(215,48,39)"],
                                        [1.0, "rgb(165,0,38)"]],
                            colorbar=dict(title='Counts per Million'),
                            name=''), row=1, col=1)
        # Add treatment heatmap - will align to gene expression y-axis
        fig.add_trace(go.Heatmap(
                            z=treatmentDf.values.tolist(),
                            x=[TREATMENT_DISPLAY_NAMES.get(col, col) for col in treatmentDf.columns.tolist()], # Use display names
                            y=treatmentDf.index.tolist(),
                            text=treatmentDf_str,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
                            colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # changed to color blind friendly
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,
                            name='',xgap=2,ygap=2), row=1, col=2)
        # Add biomarkers heatmap - will align to gene expression y-axis
        fig.add_trace(go.Heatmap(
                            z=arDf.values.tolist(),
                            x=arDf.columns.tolist(),
                            y=arDf.index.tolist(),
                            text=arDfstr_list,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
                            colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # changed to color blind friendly
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,
                            name='',xgap=2,ygap=2), row=1, col=3)
        # Add legend for Y/N values
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#FF0100', symbol='square'),  # New Y color
            marker=dict(size=20, color= '#D55E00', symbol='square'),  # New Y color changed to color blind firendly
            name='Y',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#008001', symbol='square'),  # New N color
            marker=dict(size=20, color='#0072B2', symbol='square'),  # New N color changed to color blind friendly
            name='N',
            showlegend=True
        ))
        # Update legend position and style - moved higher to avoid overlap with colorbar
        fig.update_layout(
            legend=dict(
                yanchor="top",
                y=1.15,
                xanchor="left",
                x=1.02,
                bgcolor="rgba(255, 255, 255, 0.8)",
                bordercolor="Black",
                borderwidth=1
            )
        )
        fig.update_xaxes(title_text="Gene Expression ", row=1, col=1)
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection", row=1, col=2,tickmode='linear', autorange=True)
        fig.update_xaxes(title_text="Biomarkers", row=1, col=3)
        fig.update_layout(title='Gene Expression profile with Biomarkers and Treatment Prior to Specimen Collection')
    elif ar=="withHostTreat":
        fig = make_subplots(1, 3, column_widths=[1.4,0.4, 0.2], shared_yaxes=True,horizontal_spacing=0.02)
        fig.add_trace(go.Heatmap(
                            z=treatmentDf.values.tolist(),
                            x=[TREATMENT_DISPLAY_NAMES.get(col, col) for col in treatmentDf.columns.tolist()],# Use display names
                            y=treatmentDf.index.tolist(),
                            text=treatmentDf_str,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
                            colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # changed to color blind friendly
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,
                            name='',xgap=2,ygap=2), row=1, col=2)
            
        fig.add_trace(go.Heatmap(
                            z=pdxDf.values.tolist(),
                            x=pdxDf.columns.tolist(),
                            y=pdxDf.index.tolist(),
                            text=pdxDfstr_list,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            colorscale=[[0, "#00224E"], [1, "#FEE838"]],
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,  
                            name='',xgap=2,ygap=2), row=1, col=3)
        fig.add_trace(go.Heatmap(
                            z=heatmap_df.values.tolist(),
                            x=heatmap_df.columns.tolist(),
                            y=heatmap_df.index.tolist(),
                            hovertemplate='Gene Name: %{x} <br>Sample Name: %{y}<br>Gene Expression Value: %{z:.3f}<extra></extra>',
                            #Setting the heatmap color
                            colorscale=[[0.0, "rgb(49,54,149)"],
                                        [0.1111111111111111, "rgb(69,117,180)"],
                                        [0.2222222222222222, "rgb(116,173,209)"],
                                        [0.3333333333333333, "rgb(171,217,233)"],
                                        [0.4444444444444444, "rgb(224,243,248)"],
                                        [0.5555555555555556, "rgb(254,224,144)"],
                                        [0.6666666666666666, "rgb(253,174,97)"],
                                        [0.7777777777777778, "rgb(244,109,67)"],
                                        [0.8888888888888888, "rgb(215,48,39)"],
                                        [1.0, "rgb(165,0,38)"]],
                            colorbar=dict(title='Counts per Million'),
                            name=''), row=1, col=1)
        # Add legend for Y/N values and host types
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#FF0100', symbol='square'),  # New Y color
            marker=dict(size=20, color='#D55E00', symbol='square'),  # New Y color changed to color blind friendly
            name='Y',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#008001', symbol='square'),  # New N color
            marker=dict(size=20, color='#0072B2', symbol='square'),  # New N color changed to color blind friendly
            name='N',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=20, color='#FEE838', symbol='square'),  # Keep original host type color
            name='Testosterone supplemented',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=20, color='#00224E', symbol='square'),  # Keep original host type color
            name='Castrate',
            showlegend=True
        ))
        # Update legend position and style
        fig.update_layout(
            legend=dict(
                yanchor="top",
                y=1.2,
                xanchor="left",
                x=1.02,
                bgcolor="rgba(255, 255, 255, 0.8)",
                bordercolor="Black",
                borderwidth=1
            )
        )
        fig.update_xaxes(title_text="Gene Expression ", row=1, col=1)
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection", row=1, col=2,tickmode='linear', autorange=True)
        fig.update_layout(title='Gene Expression profile with Host Types and Treatment Prior to Specimen Collection')
   
    elif ar =="all":
        # Adjust the spacing 
        fig = make_subplots(1, 4, column_widths=[1.4,0.5,0.2,0.15], shared_yaxes=True,horizontal_spacing=0.02)
        fig.add_trace(go.Heatmap(
                            z=treatmentDf.values.tolist(),
                            x=[TREATMENT_DISPLAY_NAMES.get(col, col) for col in treatmentDf.columns.tolist()],# Use display names
                            y=treatmentDf.index.tolist(),
                            text=treatmentDf_str,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
                            colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # changed to color blind friendly
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,  
                            name='Treatment Prior to Specimen Collection',xgap=2,ygap=2), row=1, col=2)
            
        fig.add_trace(go.Heatmap(
                            z=pdxDf.values.tolist(),
                            x=pdxDf.columns.tolist(),
                            y=pdxDf.index.tolist(),
                            text=pdxDfstr_list,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            colorscale=[[0, "#00224E"], [1, "#FEE838"]],
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,  
                            name=' Host Type',xgap=2,ygap=2), row=1,col= 3)
        fig.add_trace(go.Heatmap(
                            z=arDf.values.tolist(),
                            x=arDf.columns.tolist() ,
                            y=arDf.index.tolist(),
                            text=arDfstr_list,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
                            colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # changed to color blind friendly
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,  
                            name=' Biomarkers',xgap=2,ygap=2,), row=1,col= 4)
        fig.add_trace(go.Heatmap(
                            z=heatmap_df.values.tolist(),
                            x=heatmap_df.columns.tolist(),
                            y=heatmap_df.index.tolist(),
                            hovertemplate='Gene Name: %{x} <br>Sample Name: %{y}<br>Gene Expression Value: %{z:.3f}<extra></extra>',
                            #Setting the heatmap color
                            colorscale=[[0.0, "rgb(49,54,149)"],
                                        [0.1111111111111111, "rgb(69,117,180)"],
                                        [0.2222222222222222, "rgb(116,173,209)"],
                                        [0.3333333333333333, "rgb(171,217,233)"],
                                        [0.4444444444444444, "rgb(224,243,248)"],
                                        [0.5555555555555556, "rgb(254,224,144)"],
                                        [0.6666666666666666, "rgb(253,174,97)"],
                                        [0.7777777777777778, "rgb(244,109,67)"],
                                        [0.8888888888888888, "rgb(215,48,39)"],
                                        [1.0, "rgb(165,0,38)"]],
                            colorbar=dict(title='Counts per Million'),
                            name='Expression'), row=1,col= 1)
        # Add legend for Y/N values and host types
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#FF0100', symbol='square'),  # New Y color
            marker=dict(size=20, color='#D55E00', symbol='square'),  # New Y color changed to color blind friendly
            name='Y',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#008001', symbol='square'),  # New N color
            marker=dict(size=20, color='#0072B2', symbol='square'),  # New N color changed to color blind friendly
            name='N',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=20, color='#FEE838', symbol='square'),  # Keep original host type color
            name='Testosterone supplemented',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=20, color='#00224E', symbol='square'),  # Keep original host type color
            name='Castrate',
            showlegend=True
        ))
        # Update legend position and style
        fig.update_layout(
            legend=dict(
                yanchor="top",
                y=1.2,
                xanchor="left",
                x=1.02,
                bgcolor="rgba(255, 255, 255, 0.8)",
                bordercolor="Black",
                borderwidth=1
            )
        )
        fig.data[2].showscale = False
        fig.update_xaxes(title_text="Gene Expression ", row=1, col=1)
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection", row=1, col=2,tickmode='linear', autorange=True)
        fig.update_xaxes(title_text="Biomarkers", row=1, col=4)
        fig.update_layout(title='Gene Expression profile with all annotations')
   
    fig.update_layout(height=700,autosize=True)
    fig = adjustHeatmapLayout(heatmap_df, fig)
    fig.update_layout(xaxis=dict(tickmode='linear',tickangle=90, autorange=True,),yaxis=dict(title_text="Sample ID", title_standoff=25,autorange=True),yaxis_nticks=len(currentSamples))

    #Hiding the colorscale of AR types
    fig.data[0].showscale = False
    fig.data[1].showscale = False
    

    div = opy.plot(fig, auto_open=False, output_type='div', filename="heatmap_expr_all_annotations")
    return div 

def adjustHeatmapLayout(heatmap_df, fig):
    # Fix the layout with large dataset 
    num_samples = len(heatmap_df.index)
    num_genes = len(heatmap_df.columns)
    if (num_genes >= 100):
        # Dynamically set width and height based on data size
        # Adjust multipliers as needed for optimal sizing
        fig.update_layout(
            width=max(800, num_genes * 25),  
            height=max(700, num_samples * 20),  
            autosize=True
        )
    return fig

def heatmapTreat(gList, currentSamples, ar, currentTreatment):
    heatmap_df=getexpressionDf(currentSamples,gList)
    treatmentDf = getclinicalDf(currentSamples,currentTreatment)
    
    div = plotHeatmapTreat(heatmap_df, treatmentDf, ar, currentSamples)
    return div, currentTreatment

def plotHeatmapTreat(heatmap_df, treatmentDf, ar, currentSamples):
    if ar =="withTreatment":
        
        treatmentDf_str=treatmentDf.values.tolist()
        treatmentDf=treatmentDf.replace({"Y":1,"N":0}).infer_objects(copy=False)  # Use consistent values
        
        fig = make_subplots(1, 2, column_widths=[0.7, 0.3], shared_yaxes=True,horizontal_spacing=0.02)
        
        fig.add_trace(go.Heatmap(
                            z=treatmentDf.values.tolist(),
                            x=[TREATMENT_DISPLAY_NAMES.get(col, col) for col in treatmentDf.columns.tolist()],# Use display names
                            y=treatmentDf.index.tolist(),
                            text=treatmentDf_str,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
                            colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # changed to color blind friendly
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,
                            name='',xgap=3,ygap=3), row=1, col=2)
        
        fig.add_trace(go.Heatmap(
                            z=heatmap_df.values.tolist(),
                            x=heatmap_df.columns.tolist(),
                            y=heatmap_df.index.tolist(),
                            hovertemplate='Gene Name: %{x} <br>Sample Name: %{y}<br>Gene Expression Value: %{z:.3f}<extra></extra>',
                            #Setting the heatmap color
                            colorscale=[[0.0, "rgb(49,54,149)"],
                                        [0.1111111111111111, "rgb(69,117,180)"],
                                        [0.2222222222222222, "rgb(116,173,209)"],
                                        [0.3333333333333333, "rgb(171,217,233)"],
                                        [0.4444444444444444, "rgb(224,243,248)"],
                                        [0.5555555555555556, "rgb(254,224,144)"],
                                        [0.6666666666666666, "rgb(253,174,97)"],
                                        [0.7777777777777778, "rgb(244,109,67)"],
                                        [0.8888888888888888, "rgb(215,48,39)"],
                                        [1.0, "rgb(165,0,38)"]],
                            colorbar=dict(title='Counts per Million'),
                            name=''), row=1, col=1)
        # Add legend for Y/N values
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#FF0100', symbol='square'),  # New Y color
            marker=dict(size=20, color='#D55E00', symbol='square'),  # New Y color changed to color blind friendly
            name='Y',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            #marker=dict(size=20, color='#008001', symbol='square'),  # New N color
            marker=dict(size=20, color='#0072B2', symbol='square'),  # New N color changed to color blind friendly
            name='N',
            showlegend=True
        ))
        # Update legend position and style
        fig.update_layout(
            legend=dict(
                yanchor="top",
                y=1.1,
                xanchor="left",
                x=1.02,
                bgcolor="rgba(255, 255, 255, 0.8)",
                bordercolor="Black",
                borderwidth=1
            )
        )
        fig.update_layout(height=700,autosize=True)
        fig = adjustHeatmapLayout(heatmap_df, fig) 
        fig.update_layout(title='Gene Expression profile with Treatment Prior to Specimen Collection')
   
        fig.update_xaxes(title_text="Gene Expression ", row=1, col=1)
        fig.update_xaxes(title_text="Treatment Prior to Specimen Collection", row=1, col=2,tickmode='linear',tickangle=45, autorange=True)
       
        fig.update_layout( xaxis=dict(tickmode='linear',tickangle=45),yaxis=dict(title_text="Sample ID", title_standoff=25),yaxis_nticks=len(currentSamples))
        #Hiding the colorscale of AR types
        fig.data[0].showscale = False     
    div = opy.plot(fig, auto_open=False, output_type='div', filename="heatmap_expr_treatment")
    return div 

          

def heatmapHost(gList, currentSamples,ar,currentHost):
    
    pdxDf=getpdxDf(currentSamples,currentHost)
    currentSamples=pdxDf.index.tolist()
    heatmap_df=getexpressionDf(currentSamples,gList)

    div = plotHeatmapHost(heatmap_df, pdxDf, ar, currentSamples)
    return div
    
def plotHeatmapHost(heatmap_df, pdxDf, ar, currentSamples):
    if ar == "withHostType":
        pdxDfstr_list= pdxDf.values.tolist()
        pdxDf["PDX Host Type"]=pdxDf["PDX Host Type"].replace({"Testosterone supplemented":1,"Castrate":0}).infer_objects(copy=False)
        
        fig = make_subplots(1, 2, column_widths=[0.8, 0.1], shared_yaxes=True,horizontal_spacing=0.02)
        
        fig.add_trace(go.Heatmap(
                        z=pdxDf.values.tolist(),
                        x=pdxDf.columns.tolist(),
                        y=pdxDf.index.tolist(),
                        text=pdxDfstr_list,
                        hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                        colorscale=[[0, "#00224E"], [1,  "#FEE838"]],  # Custom colorscale 
                        name=''),row= 1, col=2)
        
        fig.add_trace(go.Heatmap(
                        z=heatmap_df.values.tolist(),
                        x=heatmap_df.columns.tolist(),
                        y=heatmap_df.index.tolist(),
                        hovertemplate='Gene Name: %{x} <br>Sample Name: %{y}<br>Gene Expression Value: %{z:.3f}<extra></extra>',
                        #Setting the heatmap color
                        colorscale=[[0.0, "rgb(49,54,149)"],
                                    [0.1111111111111111, "rgb(69,117,180)"],
                                    [0.2222222222222222, "rgb(116,173,209)"],
                                    [0.3333333333333333, "rgb(171,217,233)"],
                                    [0.4444444444444444, "rgb(224,243,248)"],
                                    [0.5555555555555556, "rgb(254,224,144)"],
                                    [0.6666666666666666, "rgb(253,174,97)"],
                                    [0.7777777777777778, "rgb(244,109,67)"],
                                    [0.8888888888888888, "rgb(215,48,39)"],
                                    [1.0, "rgb(165,0,38)"]],
                        colorbar=dict(title='CPM(counts)'),
                        name=''), row=1,col= 1)
        # Add legend for host type values
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=20, color='#FEE838', symbol='square'),
            name='Testosterone supplemented',
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=20, color='#00224E', symbol='square'),
            name='Castrate',
            showlegend=True
        ))
        # Update legend position and style
        fig.update_layout(
            legend=dict(
                yanchor="top",
                y=1.1,
                xanchor="left",
                x=1.02,
                bgcolor="rgba(255, 255, 255, 0.8)",
                bordercolor="Black",
                borderwidth=1
            )
        )
        fig.update_layout(height=700,autosize=True)
        fig = adjustHeatmapLayout(heatmap_df, fig) 
        fig.update_layout(title='Gene Expression profile with Host Types')
   
        fig.update_layout(yaxis=dict(title_text="Sample ID", title_standoff=25),yaxis_nticks=len(currentSamples))
        fig.update_xaxes(title_text="Gene Expression ", row=1, col=1,tickmode='linear',tickangle=45, autorange=True)
        
        fig.data[0].showscale = False     
    div = opy.plot(fig, auto_open=False, output_type='div', filename="heatmap_expr_host")
    return div 

#Initial processing data for heatmap with AR or sample types, or both of them. 
#heatmapAr(geneList, sample_gene_df, ar)
def heatmapAr(gList, currentSamples, ar,currentMarkers):
    heatmap_df=getexpressionDf(currentSamples,gList)
    arDf=getarDf(currentSamples,currentMarkers)

    div = plotHeatmapAr(currentSamples, gList, heatmap_df, arDf, ar)
    return div

#Modifying data and plotting heatmap with AR or sample types or both of them.
def plotHeatmapAr(currentSamples, gList, heatmap_df, arDf, ar):
    if ar == 'withMarkers':
            
            arDfstr_list=arDf.values.tolist()
            arDf=arDf.replace({"Y":1,"N":0}).infer_objects(copy=False)
            fig = make_subplots(1, 2, column_widths=[0.8, 0.2], shared_yaxes=True,horizontal_spacing=0.02)
           
            fig.add_trace(go.Heatmap(
                            z=arDf.values.tolist(),
                            x=arDf.columns.tolist() ,
                            y=arDf.index,
                            text=arDfstr_list,
                            hovertemplate='Sample Name: %{y}<br> %{x} : %{text}',
                            #colorscale=[[0, "#008001"], [1, "#FF0100"]],  # New Y/N colors
                            colorscale=[[0, "#0072B2"], [1, "#D55E00"]],  # New Y/N colors changed to color blind friendly
                            zmin=0,  # Fix the range to match the colorscale
                            zmax=1,  
                            name='',xgap=3,ygap=3), row=1, col=2)
                  
            fig.add_trace(go.Heatmap(
                            z=heatmap_df.values.tolist(),
                            x=heatmap_df.columns.tolist(),
                            y=heatmap_df.index.tolist(),
                            hovertemplate='Gene Name: %{x} <br>Sample Name: %{y}<br>Gene Expression Value: %{z:.3f}<extra></extra>',
                            #Setting the heatmap color
                            colorscale=[[0.0, "rgb(49,54,149)"],
                                        [0.1111111111111111, "rgb(69,117,180)"],
                                        [0.2222222222222222, "rgb(116,173,209)"],
                                        [0.3333333333333333, "rgb(171,217,233)"],
                                        [0.4444444444444444, "rgb(224,243,248)"],
                                        [0.5555555555555556, "rgb(254,224,144)"],
                                        [0.6666666666666666, "rgb(253,174,97)"],
                                        [0.7777777777777778, "rgb(244,109,67)"],
                                        [0.8888888888888888, "rgb(215,48,39)"],
                                        [1.0, "rgb(165,0,38)"]],
                            colorbar=dict(title='Counts per Million'),
                            name=''), row=1, col=1)
            fig.update_layout(height=700,autosize=True)
            # Add legend for Y/N values
            fig.add_trace(go.Scatter(
                x=[None], y=[None],
                mode='markers',
                #marker=dict(size=20, color='#FF0100', symbol='square'),  # New Y color
                marker=dict(size=20, color='#D55E00', symbol='square'),  # New Y color changed to color blind friendly
                name='Y',
                showlegend=True
            ))
            fig.add_trace(go.Scatter(
                x=[None], y=[None],
                mode='markers',
                #marker=dict(size=20, color='#008001', symbol='square'),  # New N color
                marker=dict(size=20, color='#0072B2', symbol='square'),  # New N color changed to color blind friendly
                name='N',
                showlegend=True
            ))
            # Update legend position and style
            fig.update_layout(
                legend=dict(
                    yanchor="top",
                    y=1.1,
                    xanchor="left",
                    x=1.02,
                    bgcolor="rgba(255, 255, 255, 0.8)",
                    bordercolor="Black",
                    borderwidth=1
                )
            )
            fig = adjustHeatmapLayout(heatmap_df, fig) 
            
            fig.update_layout(title='Gene Expression profile with Biomarkers')
            fig.update_layout(yaxis=dict(title_text="Sample ID", title_standoff=25),yaxis_nticks=len(currentSamples))
            fig.update_xaxes(title_text="Gene Expression ", row=1, col=1,tickmode='linear',tickangle=45, autorange=True)
            fig.update_xaxes(title_text="Biomarkers ", row=1, col=2,tickmode='linear',tickangle=45, autorange=True)
       
            fig.data[0].showscale = False
            return opy.plot(fig, auto_open=False, output_type='div', filename="heatmap_expr_biomarkers")
       
    div = opy.plot(fig, auto_open=False, output_type='div', filename="heatmap_expr_biomarkers")
    return div


# Plot tool with expression 
def removeGeneFromPlot(request):
     if request.method == 'POST':
        # Initialize global data if not already loaded
        initialize_global_data()
        plotType = request.POST.get('plotType')
        ar = request.POST.get('ar')
        json_data = request.POST.get('jsonData') 
        data ={}
        if json_data:
            data = json.loads(json_data)
        geneList = data.get('geneList',[])
        currentSamples = data.get('currentSamples',[])
        currentMarkers = data.get('currentMarkers',[])
        currentTreatment = data.get('currentTreatment',[])
        currentHost = data.get('currentHost',[])
        
        
        # Gene Form 
        rmGene = request.POST.get('removeGene')
        addGene = request.POST.get('addGene')
        
        # Initialize error message
        geneError = ""

        if rmGene:
            if rmGene.upper() in geneList:
                geneList.remove(rmGene.upper())
            else:
                geneError = f"Gene '{rmGene.upper()}' is not included in the current plot."
        
        if addGene:
            if addGene.upper() in geneList:
                geneError = f"Gene '{addGene.upper()}' is already included in the current plot."
            elif addGene.upper() not in newGeneNames:
                geneError = f"Gene '{addGene.upper()}' is not present in the data."
            else:
                # Gene is valid and not in list, add it
                geneList.append(addGene.upper())
        # Return current result if no gene input
        
        #Sample Form 
        rmSample = request.POST.get('removeSample')
        addSample = request.POST.get('addSample')
        
        # Initialize sample error message
        sampleError = ""
        
        if rmSample:
            if rmSample in currentSamples:
                currentSamples.remove(rmSample)
            else:
                sampleError = f"Sample '{rmSample}' is not included in the current plot."
        
        if addSample:
            if addSample in currentSamples:
                sampleError = f"Sample '{addSample}' is already included in the current plot."
            elif addSample not in allSamples:
                sampleError = f"Sample '{addSample}' is not present in the data."
            else:
                # Sample is valid and not in list, add it
                currentSamples.append(addSample) 
        rmSampleList = [x for x in currentSamples if x not in allSamples] + [x for x in allSamples if x not in currentSamples]
        addableSamples = [x for x in allSamples if x not in currentSamples]
        # TODO: check whether we need allSamplesPdx 
        
        # Marker form
        rmMarkers= request.POST.get("removeMarkers")
        if rmMarkers:
            if rmMarkers in currentMarkers:
                currentMarkers.remove(rmMarkers)    
        addMarkers= request.POST.get("addMarkers")
        if addMarkers:
            if addMarkers not in currentMarkers:
                currentMarkers.append(addMarkers)  
        rmMarkersList = [x for x in currentMarkers if x not in allMarkers] + [x for x in allMarkers if x not in currentMarkers]
        addableMarkers = [x for x in allMarkers if x not in currentMarkers] 
       
        # Treatment form
        rmTreatment = request.POST.get('removeTreatment')
        addTreatment = request.POST.get('addTreatment')
        if rmTreatment:
            if rmTreatment in currentTreatment:
                currentTreatment.remove(rmTreatment)
        if addTreatment:
            if addTreatment not in currentTreatment:
                currentTreatment.append(addTreatment)
        rmTreatmentList = [x for x in currentTreatment if x not in allTreatment] + [x for x in allTreatment if x not in currentTreatment]
        addableTreatment= [x for x in allTreatment if x not in currentTreatment]  
              
        # Host type
        removeHost = request.POST.get('removeHost')
        addHost = request.POST.get('addHost')
        if removeHost:
           currentHost.remove(removeHost)
        if addHost:
            currentHost.append(addHost)
        rmHostType = [x for x in currentHost if x not in allHost] + [x for x in allHost if x not in currentHost]
        addableHostType = [x for x in allHost if x not in currentHost] 
               
        # subplot
        changeAr = request.POST.get('changeGroupBy')
        if changeAr != 'noAr':
            ar = changeAr
 
        if len(geneList) != 0:
            if plotType == 'heatmapT':
                if ar == 'noAr':
                    src = heatmap(geneList, currentSamples)
                elif ar =="withMarkers":
                    src = heatmapAr(geneList, currentSamples, ar,currentMarkers)
                elif ar =="withHostType":
                    src= heatmapHost(geneList,currentSamples, ar,currentHost)
                elif ar== "withTreatment":   
                    src,currentTreatment= heatmapTreat(geneList, currentSamples, ar, currentTreatment)
                else:
                    src = heatmapAll(geneList, currentSamples, ar,currentHost,currentMarkers,currentTreatment)
               
            elif plotType == 'boxplotT':
                src = boxplot(geneList,sample_gene_df,currentSamples)
            
            searchGeneNames =  [x for x in newGeneNames if x not in geneList]
            context = {'plot': src, 'geneList': json.dumps(geneList), 'searchGeneNames': searchGeneNames,'currentSamples':json.dumps(currentSamples), 'addableSamples':addableSamples,
                    'plotType':plotType,'currentMarkers':currentMarkers,
                    'currentMarkers_list':currentMarkers,'addableMarkers':addableMarkers,
                    'currentTreatment':currentTreatment, 'addableTreatment':addableTreatment,
                    'annotations':ar,'currentHost':currentHost,'rmMarkersList':json.dumps(rmMarkersList),'rmTreatmentList':json.dumps(rmTreatmentList),'rmHostType':rmHostType,'addableHostType':addableHostType,
                    'geneError':geneError, 'sampleError':sampleError}  # Add both error messages
            return render(request, 'mutations/plot.html', context)
        else:
            # If no genes but we have errors, show them with empty plot context
            if geneError or sampleError:
                context = {'geneError': geneError, 'sampleError': sampleError, 'geneList': json.dumps([]), 'currentSamples':json.dumps(currentSamples),
                      'plotType':plotType, 'annotations':ar}
                return render(request, 'mutations/plot.html', context)
            else:
                # Get gene input from request if available
                addGene = request.POST.get('addGene', '')
                rmGene = request.POST.get('removeGene', '')
                gene_input = addGene if addGene else (rmGene if rmGene else 'your input')
                info = f'No expression data for gene {gene_input}, please return.'
                return render(request, 'mutations/error.html', {'notMatch': info})

           
def removeSampleFromPlotX(request):
    try:
        # Initialize global data if not already loaded
        initialize_global_data()
        if request.method == 'POST':
            rmSample = request.POST.get('removeSample')
            if rmSample in currentSamples:
                    currentSamples.remove(rmSample)
            rmSampleList = [x for x in currentSamples if x not in allSamples] + [x for x in allSamples if x not in currentSamples]
            if len(currentSamples) !=0:
                src=getPdxExpressionSub(currentSamples)
                context={'plot': src,'annotations':ar,'plotType':plotType,
                "currentSamples":currentSamples,"addableSamples":addableSamples}
                return render(request, 'plot_box.html', context)
                
            else:
                rmSample = request.POST.get('removeSample', '')
                info = f"Sample {rmSample} not found, please return"
                return render(request, 'plot_box.html', {'noGene': info})
    except:
        info="Please reload the page and operate again"
        return render(request, 'plot_box.html', {'noGene': info}) 

def addSampleToPlotX(request):
    try:
        # Initialize global data if not already loaded
        initialize_global_data()
        if request.method == 'POST':
            addSample = request.POST.get('addSample')
            if addSample in allSamples and addSample not in currentSamples:
                currentSamples.append(addSample)
            rmSampleList = [x for x in currentSamples if x not in allSamples] + [x for x in allSamples if x not in currentSamples]
            if len(currentSamples) !=0:
                src=getPdxExpressionSub(currentSamples)
                context={'plot': src,'annotations':ar,'plotType':plotType,
                "currentSamples":currentSamples,'addableSamples':json.dumps(rmSampleList)}
                return render(request, 'plot_box.html', context)
                
            else:
                info = f"Sample {addSample} not found, please return"
                return render(request, 'plot_box.html', {'noGene': info})
    except:
        info="Please reload the page and operate again"
        return render(request, 'plot_box.html', {'noGene': info}) 

#Autocomplete searching function.
class GeneNameAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        from mutations.models import Gene_Details_All
        from django.db.models import Q
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return Gene_Details.objects.none()
        
        # Search in gene_details_merged first
        qs1 = Gene_Details.objects.all()
        # Also search in gene_details for genes not in merged table
        merged_symbols = list(Gene_Details.objects.values_list('gene_symbol', flat=True))
        qs2 = Gene_Details_All.objects.exclude(gene_symbol__in=merged_symbols)

        if self.q:
            # Fix: use gene_name instead of name, and search both name and symbol
            qs1 = qs1.filter(
                Q(gene_name__istartswith=self.q) | Q(gene_symbol__istartswith=self.q)
            )
            qs2 = qs2.filter(
                Q(gene_name__istartswith=self.q) | Q(gene_symbol__istartswith=self.q)
            )
        
        # Return qs1 as the primary queryset
        # Note: qs2 results are not included in the queryset return, but the global
        # newGeneNames_ex list (updated to include both tables) provides complete gene list
        # for other autocomplete mechanisms. For full search functionality, use searchByGene endpoint.
        return qs1
    
    def get_results(self, context):
        """Override to include results from both tables"""
        from mutations.models import Gene_Details_All
        from django.db.models import Q
        
        # Get results from merged table (primary) - this returns model instances
        results = list(super().get_results(context))
        
        # If there's a search query, also get results from all table
        if self.q:
            merged_symbols = list(Gene_Details.objects.values_list('gene_symbol', flat=True))
            qs2 = Gene_Details_All.objects.exclude(gene_symbol__in=merged_symbols).filter(
                Q(gene_name__istartswith=self.q) | Q(gene_symbol__istartswith=self.q)
            )[:10]
            
            # Add results from all table as model instances (Select2QuerySetView expects model instances)
            # We'll create a simple wrapper or just add the Gene_Details_All instances
            # Note: The view will handle conversion to JSON format
            results.extend(list(qs2))
        
        return results

#Converting a list to a string. A supporting function for Plot.
def convertListToString(org_list, seperator=', '):
    """ Convert list to string, by joining all item in list with given separator.
        Returns the concatenated string """
    return seperator.join(org_list)

# The Mutation & Cnv plot Functions
def plotMutationCnv(request):
    # Initialize global data if not already loaded
    initialize_global_data()
    return render(
        request, 'mutations/plotMutationCnv.html',
        {'searchGeneNames': json.dumps(newGeneNames),
        'newSampleID':json.dumps(newSampleID),
        'allSamples':json.dumps(allSamples)}
        )

def getSplit_pdx(sampleIdSelect):
    # Initialize global data if not already loaded
    initialize_global_data()
    textSample=[]
    notMatchSample=[]
    currentSample=[]
    if sampleIdSelect:
        sampleIdSelect = sampleIdSelect.splitlines()
        for i in sampleIdSelect:
            i = i.strip()
            textSample.append(i)
    for i in textSample:
        if i in list(allSamplesPdx):
            currentSample.append(i)
        else:
            notMatchSample.append(i)
    return currentSample,notMatchSample

def plot_mutation_cnv_result(request): 
    if request.method == 'POST':
        # Initialize global data if not already loaded
        initialize_global_data()
        if 'plot_mutation_cnv_result' in request.POST:
            query = request.POST.get('plotQ')
            file = request.FILES.get('fileData')
            defaultGene = request.POST.get('defaultGene')
            sampleIdSelect=request.POST.get("sampleIdSelect")
            sampleIdFile = request.FILES.get('sampleIdFile')

            plotType = request.POST.get('plotType')

            if query or file or defaultGene=='defaultGene':
                # Validate gene list line limit first (before processing samples)
                if query:
                    query_lines = query.splitlines()
                    # Check line limit (< 500 lines)
                    non_empty_lines = [line.strip() for line in query_lines if line.strip()]
                    if len(non_empty_lines) >= 500:
                        info = 'Gene list must be less than 500 lines. Please reduce the number of lines.'
                        return render(request, 'mutations/error.html', {'notMatch': info})
                
                # At start: gene stored list/ invalid gene name list both are empty lists
                geneList = []
                notMatchGenes = []
                notMatchSample = []

                # Process sample ID input (text or file)
                sampleIdText = ''
                if sampleIdSelect:
                    # Handle text input
                    sampleIdText = sampleIdSelect
                elif sampleIdFile:
                    # Handle file input
                    try:
                        file_name = sampleIdFile.name.lower()
                        if file_name.endswith(('.txt', '.csv')):
                            sample_df = pd.read_csv(sampleIdFile, header=None)
                            sampleIdText = '\n'.join(sample_df.iloc[:, 0].astype(str).tolist())
                        elif file_name.endswith('.xlsx'):
                            sample_df = pd.read_excel(sampleIdFile, header=None)
                            sampleIdText = '\n'.join(sample_df.iloc[:, 0].astype(str).tolist())
                        else:
                            error = 'Sample ID file must be .txt, .csv, or .xlsx type'
                            return render(request, 'mutations/plotMutationCnv.html', {
                                'errorSampleFile': error,
                                'searchGeneNames': json.dumps(newGeneNames),
                                'newSampleID': json.dumps(newSampleID),
                                'allSamples': json.dumps(allSamples)
                            })
                    except Exception as e:
                        error = f'Error reading sample ID file: {str(e)}'
                        return render(request, 'mutations/plotMutationCnv.html', {
                            'errorSampleFile': error,
                            'searchGeneNames': json.dumps(newGeneNames),
                            'newSampleID': json.dumps(newSampleID),
                            'allSamples': json.dumps(allSamples)
                        })
                
                # Process the sample IDs
                if sampleIdText:
                    currentSamples, notMatchSample = getSplit_pdx(sampleIdText)
                else:
                    currentSamples = list(allSamplesPdx)
                
                if len(currentSamples) == 0:
                    # Format the input sample list
                    if sampleIdText:
                        sample_list = [s.strip() for s in sampleIdText.splitlines() if s.strip()]
                        sample_input = convertListToString(sample_list)
                    else:
                        sample_input = ''
                    info = f'Sample {sample_input} not found, please return'
                    return render(request, 'mutations/error.html', {'notMatch': info})
                
                # Get input Gene Names
                if query:
                    query = query.splitlines()
                    text = []
                    for i in query:
                        i = i.strip()
                        text.append(i)
                elif file:
                    if file.name.endswith('.txt') or file.name.endswith('.csv'):
                        text = pd.read_csv(file, header=None)
                        text = text.iloc[:, 0]
                    elif file.name.endswith('.xlsx'):
                        text = pd.read_excel(file, header=None)
                        text = text.iloc[:, 0]
                    else:
                        error = 'File is not .txt, .csv or .xlsx type'
                        return render(request, 'mutations/error.html', {'notMatch': error})
                elif defaultGene:
                    text=["AR", "TP53", "RB1", "ASCL1","KLK2","KLK3","CHGA","SYP",
                    "FOLH1","MYC","CHD7","EZH2","PTEN","CDH1","PIK3CB","BRAF","BRCA2",
                    "SPOP","AKT1","ATM","FOXA1","APC", "PIK3CA","CDK12"]
            
                for i in text:
                    if i in newGeneNames:
                        geneList.append(i)
                    else:
                        notMatchGenes.append(i)

                geneList = list(set(geneList))
                
                if len(geneList) != 0:
                    # 1. Initialize our new variables so they always exist added by SK
                    plot_filename = ""
                    plot_path = ""
                    src = ""
                    #-------------------------
                    if plotType == 'mutationT':
                        # 2. Catch the unique filename and build the path added by SK
                        plot_filename = mutation_plot(geneList, currentSamples)
                        plot_path = f"pics/{plot_filename}"
                        #src = mutation_plot(geneList, currentSamples)
                    else:  
                        # CNV plot uses the generic 'src' variable for the raw HTML
                        src = cnv_plot(geneList, currentSamples)
                        
                    notMatch = ''
                    noGene = ''
                    
                    if len(notMatchGenes) != 0:
                        notMatchGenes = convertListToString(notMatchGenes)
                        noGene += ('Genes Not Found: ' + notMatchGenes + '\n\r' ) 
                    if len(notMatchSample) !=0:
                        notMatchSample=convertListToString(notMatchSample)
                        notMatch += ('Sample Not Found: ' + notMatchSample)
                    addableSamples=list(set(allSamples)-set(currentSamples))    
                    addableGeneNames =  list(set(newGeneNames) - set(geneList))
                    
                    context = {
                        'noGene':noGene,'notMatch': notMatch,  # Not matched Gene/Samples, Used for reminder messages
                        'plot': src, 'plotType':plotType,
                        # 3. CRITICAL: Add our new variables to the context dictionary! by SK
                        'plot_filename': plot_filename,
                        'plot_path': plot_path,

                        'geneList': json.dumps(geneList), 'searchGeneNames': addableGeneNames,  # Current Genes and Addable Genes
                        'currentSamples':currentSamples, 'addableSamples': addableSamples,  # Current Samples and Addable Samples
                    }
                       
                    return render(request, 'mutations/plot-mutation-cnv-result.html', context)
                        
                else:
                    # Get gene input for error message
                    if notMatchGenes:
                        gene_input = convertListToString(notMatchGenes)
                    else:
                        # Convert text to string if available
                        if isinstance(text, list):
                            gene_input = convertListToString(text)
                        elif hasattr(text, 'tolist'):
                            gene_input = convertListToString(text.tolist())
                        else:
                            gene_input = str(text) if text else 'your input'
                    info = f'No expression data for gene {gene_input}, please return.'
                    return render(request, 'mutations/error.html', {'notMatch': info})
            else:
                info ="Please enter valid gene names."
                return render(request, 'mutations/error.html', {'notMatch': info})
        else:
            info = "Invalid request. Please submit the form properly."
            return render(request, 'mutations/error.html', {'notMatch': info})
    else:
        info = "This endpoint only accepts POST requests."
        return render(request, 'mutations/error.html', {'notMatch': info})
            
## Remove/Add Gene/Sample Button Function for M&C plot page   
# Updated Oct 13   
        
def removeSampleNewTest(request):
    if request.method == 'POST':
        # Initialize global data if not already loaded
        initialize_global_data()
        plotType = request.POST.get('plotType')
        json_data = request.POST.get('jsonData') 
        data ={}
        if json_data:
            data = json.loads(json_data)
        geneList = data.get('geneList',[])              # Current Genes
        currentSamples = data.get('currentSamples',[])  # Current Samples
        
        # Gene Form 
        rmGene = request.POST.get('removeGene')
        addGene = request.POST.get('addGene')
        
        # Initialize error messages
        notMatch=""
        geneError = ""
        
        if rmGene:
            if rmGene.upper() in geneList:
                geneList.remove(rmGene.upper())
            else:
                if rmGene.upper() in newGeneNames:
                    geneError = f"Gene '{rmGene.upper()}' is not included in the current plot."
                else:
                    geneError = f"Gene '{rmGene.upper()}' is not present in the data."
        
        if addGene:
            if addGene.upper() in geneList:
                geneError = f"Gene '{addGene.upper()}' is already included in the current plot."
            elif addGene.upper() not in newGeneNames:
                geneError = f"Gene '{addGene.upper()}' is not present in the data."
            else:
                # Gene is valid and not in list, add it
                geneList.append(addGene.upper())
                
                
        # Sample From
        rmSample = request.POST.get('removeSample')
        addSample = request.POST.get('addSample')
        
        # Initialize sample error message
        sampleError = ""
        
        if rmSample:
            if rmSample in currentSamples:
                currentSamples.remove(rmSample)
            else:
                if rmSample in allSamplesPdx:
                    sampleError = f"Sample '{rmSample}' is not included in the current plot."
                else:
                    sampleError = f"Sample '{rmSample}' is not present in the data."
        
        if addSample:
            if addSample in currentSamples:
                sampleError = f"Sample '{addSample}' is already included in the current plot."
            elif addSample not in allSamplesPdx:
                sampleError = f"Sample '{addSample}' is not present in the data."
            else:
                # Sample is valid and not in list, add it
                currentSamples.append(addSample)
        rmSampleList = [x for x in currentSamples if x not in allSamples] + [x for x in allSamples if x not in currentSamples]
        addableSamples = [x for x in allSamplesPdx if x not in currentSamples]

        if len(geneList) !=0:
            # 1. Initialize our dynamic variables for plot added by SK
            plot_filename = ""
            plot_path = ""
            src = ""

            if plotType == 'mutationT':
                # 2. Catch the dynamic filename and build the path by SK
                plot_filename = mutation_plot(geneList, currentSamples)
                plot_path = f"pics/{plot_filename}"
                #src = mutation_plot(geneList, currentSamples)
            else:  
                # CNV plot fallback
                src = cnv_plot(geneList, currentSamples)

                
            addableGeneNames =  [x for x in newGeneNames if x not in geneList] 
            # 3. Add the new variables to the context dictionary
            context = {'plot': src, 
                    'plot_filename': plot_filename,
                    'plot_path': plot_path,    
                    'geneList': json.dumps(geneList), 'searchGeneNames': addableGeneNames,
                    'currentSamples':json.dumps(currentSamples), 'addableSamples':addableSamples,
                    'plotType':plotType, 'notMatch':notMatch, 'geneError': geneError, 'sampleError': sampleError
                    }
            
            return render(request, 'mutations/plot-mutation-cnv-result.html', context)
            
            
        else: 
            # Get gene input from request if available
            addGene = request.POST.get('addGene', '')
            rmGene = request.POST.get('removeGene', '')
            gene_input = addGene if addGene else (rmGene if rmGene else 'your input')
            info = f'No expression data for gene {gene_input}, please return.'
            return render(request, 'mutations/error.html', {'notMatch': info})


def mutation_plot(gList, currentSamples):
    """
    Generate a mutation plot for given genes and samples.
    
    Args:
        gList: List of gene symbols to plot
        currentSamples: List of sample IDs to include
        
    Note: This function plots all PDX IDs of the given sample IDs
    """
    
    # Sort genes and samples alphabetically
    gList = sorted([g.upper() for g in gList])
    currentSamples = sorted(currentSamples)
    
    # Query mutation data for the specified genes and samples
    query = """
    SELECT p.sample_id, p.pdx_id, c.gene_symbol, c.consequence
    FROM mutations_curated c, pdx_details p
    WHERE c.experiments_pdx_details_id = p.id
    AND c.gene_symbol IN %s
    AND p.pdx_id IN %s
    ORDER BY c.gene_symbol;
    """
    cur = connection.cursor()
    cur.execute(query, (tuple(gList), tuple(currentSamples)))
    results = cur.fetchall()
    """
    # Define mapping for consequence values and markers
    conse_map = {
        "missense_variant,splice_region_variant": "missense(splice_region) variant",
        "frameshift_variant,splice_region_variant": "frameshift(splice_region) variant)",
        "inframe_insertion,splice_region_variant": "inframe insertion(splice_region variant)",
        "splice_donor_variant,non_coding_transcript_variant": "splice_donor(non_code_transcript) variant"
    }
    """
    # 1. Map consequence values to standardized, CLEAN names
    conse_map = {
        "missense_variant,splice_region_variant": "Missense(splice region) variant",
        "frameshift_variant,splice_region_variant": "Frameshift(splice region) variant",
        "inframe_insertion,splice_region_variant": "Inframe insertion(splice region variant)",
        "splice_donor_variant,non_coding_transcript_variant": "Splice donor(non code transcript) variant"
    }
    """
    # Define all possible mutation types
    mutation_types = [
        "missense_variant", "stop_gained", "frameshift_variant",
        "splice_donor_variant", "missense(splice_region) variant", "splice_acceptor_variant",
        "frameshift(splice_region) variant)", "inframe insertion(splice_region variant)", "inframe_insertion",
        "start_lost", "inframe_deletion", "splice_donor(non_code_transcript) variant", "stop_lost", "GSR"
    ]
    """
    # 2. Update all possible mutation types to be CLEAN
    mutation_types = [
        "Missense variant", "Stop gained", "Frameshift variant",
        "Splice donor variant", "Missense(splice region) variant", "Splice acceptor variant",
        "Frameshift(splice region) variant", "Inframe insertion(splice region variant)", "Inframe insertion",
        "Start lost", "Inframe deletion", "Splice donor(non code transcript) variant", "Stop lost", "GSR"
    ]
    occurred_mutation_list = set()
    
    # Initialize dictionary for storing mutation data
    new_dict = {gene_symbol: {sample_id: None for sample_id in currentSamples} for gene_symbol in gList}

    # Process mutation data
    for row in results: 
        pdx_id = row[1]
        gene_symbol = row[2]
        conse_value = row[3]
        
        # Map consequence values to standardized names
        if conse_value in conse_map:
            conse_value = conse_map[conse_value]
        # --- NEW FIX: Clean all other values immediately added by SK ---
        elif conse_value:
            parts = str(conse_value).split(',')
            clean_parts = []
            for p in parts:
                p = p.strip().replace('_', ' ')
                # Capitalize first letter, keep things like GSR intact
                clean_p = p[0].upper() + p[1:] if len(p) > 0 else p
                clean_parts.append(clean_p)
            conse_value = ','.join(clean_parts)
        # ---------------------------------------------------
        if conse_value in mutation_types:
            occurred_mutation_list.add(conse_value)

        if gene_symbol in new_dict:
            gene_dict = new_dict[gene_symbol]
            
            if pdx_id in gene_dict: 
                if conse_value is not None:
                    if gene_dict[pdx_id] is None:
                        gene_dict[pdx_id] = conse_value
                    else:
                        if gene_dict[pdx_id] != conse_value:
                            gene_dict[pdx_id] = gene_dict[pdx_id] + ',' + conse_value
            else:
                gene_dict[pdx_id] = conse_value

    # Create and sort DataFrame alphabetically by both index (samples) and columns (genes)
    df_mut = pd.DataFrame.from_dict(new_dict)
    df_mut = df_mut.sort_index(axis=0)  # Sort samples (rows) alphabetically
    df_mut = df_mut.sort_index(axis=1)  # Sort genes (columns) alphabetically
   
    """
    # Define mutation markers with colors and styles
    mutation_markers_origin = {
        "missense_variant": dict(marker="fill", color="#D41159", zindex=1),
        "stop_gained": dict(marker="fill", color="#E66218", linewidth=0.6, zindex=0),
        "frameshift_variant": dict(marker="fill", color="#40B0A6", zindex=1),
        "splice_donor_variant": dict(marker="fill", color="#BB7426", width=0.6, height=0.5, linewidth=0.6, zindex=2),
        "missense(splice_region) variant": dict(marker="fill", color="#D35FB7", linewidth=0.6, zindex=0),
        "splice_acceptor_variant": dict(marker="fill", color="#99D8C9", linewidth=0.6, zindex=0),
        "frameshift(splice_region) variant)": dict(marker="fill", color="#AE2801", width=0.6, height=0.5, linewidth=0.6, zindex=3),
        "inframe insertion(splice_region variant)": dict(marker="fill", color="lime", width=0.6, height=0.5, linewidth=0.6, zindex=2),
        "inframe_insertion": dict(marker="fill", color="#739869", width=0.6, height=0.5, linewidth=0.6, zindex=2),
        "start_lost": dict(marker="fill", color="#1E88E5", linewidth=0.6, height=0.5, zindex=0),
        "inframe_deletion": dict(marker="fill", color="#DEB527", linewidth=0.6, height=0.5, zindex=0),
        "splice_donor(non_code_transcript) variant": dict(marker="fill", color="#989A41", linewidth=0.6, height=0.5, zindex=0),
        "stop_lost": dict(marker="fill", color="#006CD1", height=0.5, zindex=2),
        "GSR": dict(marker="fill", color="#FF6B9D", linewidth=0.6, height=0.5, zindex=0),
    }
    """
    # 3. Define mutation markers with the exact CLEAN keys
    mutation_markers_origin = {
        "Missense variant": dict(marker="fill", color="#D41159", zindex=1),
        "Stop gained": dict(marker="fill", color="#E66218", linewidth=0.6, zindex=0),
        "Frameshift variant": dict(marker="fill", color="#40B0A6", zindex=1),
        "Splice donor variant": dict(marker="fill", color="#BB7426", width=0.6, height=0.5, linewidth=0.6, zindex=2),
        "Missense(splice region) variant": dict(marker="fill", color="#D35FB7", linewidth=0.6, zindex=0),
        "Splice acceptor variant": dict(marker="fill", color="#99D8C9", linewidth=0.6, zindex=0),
        "Frameshift(splice region) variant": dict(marker="fill", color="#AE2801", width=0.6, height=0.5, linewidth=0.6, zindex=3),
        "Inframe insertion(splice region variant)": dict(marker="fill", color="lime", width=0.6, height=0.5, linewidth=0.6, zindex=2),
        "Inframe insertion": dict(marker="fill", color="#739869", width=0.6, height=0.5, linewidth=0.6, zindex=2),
        "Start lost": dict(marker="fill", color="#1E88E5", linewidth=0.6, height=0.5, zindex=0),
        "Inframe deletion": dict(marker="fill", color="#DEB527", linewidth=0.6, height=0.5, zindex=0),
        "Splice donor(non code transcript) variant": dict(marker="fill", color="#989A41", linewidth=0.6, height=0.5, zindex=0),
        "Stop lost": dict(marker="fill", color="#006CD1", height=0.5, zindex=2),
        "GSR": dict(marker="fill", color="#FF6B9D", linewidth=0.6, height=0.5, zindex=0),
    }
    
    # Filter markers to only include those present in the data
    mutation_markers = {key: mutation_markers_origin[key] for key in occurred_mutation_list if key in mutation_markers_origin}
    
    # Adjust figure size based on data dimensions
    figsize = [12, 10]
    if len(currentSamples) <= 4:
        # Ensure minimum width to accommodate right plot (rightplot=True)
        # With 1-2 samples, need at least 8 inches to prevent overlap
        figsize[0] = max(len(currentSamples) + 3, 8)
    if len(gList) <= 4:
        figsize[1] = len(gList) + 3
        
    if len(currentSamples) >= 52:
        figsize[0] = len(currentSamples)/3.5
    if len(gList) >= 65:
        figsize[1] = len(gList)/4.5

    # Create and configure the oncoprint plot
    # After transpose: genes become rows, samples become columns
    df_final = df_mut.T
    # Ensure both axes are sorted alphabetically (genes as rows, samples as columns)
    df_final = df_final.sort_index(axis=0)  # Sort genes (rows) alphabetically
    df_final = df_final.sort_index(axis=1)  # Sort samples (columns) alphabetically
    """
    op = pyoncoprint.OncoPrint(df_final)
    
    fig, axes = op.oncoprint(
        mutation_markers,
        figsize=figsize,
        gap=[0.1, 0.1],
        gene_sort_method='unsorted',  # Keep unsorted since we pre-sorted the dataframe
        #title="Heatmap of Mutations on All Frequently Occurred Gene Samples",
        title="Heatmap of Mutations in PDX samples and Genes",
        sample_sort_method='unsorted',  # Keep unsorted since we pre-sorted the dataframe
        ratio_template="{0:.1%}",
        legend=True,
        topplot=True,
        rightplot=True
    )
    
    # Configure plot appearance
    main_ax = axes[0]
    main_ax.tick_params(axis='x', rotation=60)
    
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    fig.patch.set_facecolor('white')
    fig.tight_layout()
    
    # Update legend
    legend_ax = axes[5]
    if legend_ax:
        legend_ax.set_yticklabels(['Genetic alterations'])
    
    
    # Save the plot
    plt.savefig("static/pics/M&C_mutation.png")
    return None
    """
    # --- FIX 1: Smart Scaling Logic ---
    num_x_items = len(df_final.columns)
    num_y_items = len(df_final.index)

    legend_rows = len(occurred_mutation_list)
    min_legend_height = legend_rows * 0.5 + 3

    # Calculate dynamic width and height based on exactly how many items exist
    fig_width = max(7, num_x_items * 0.25 + 3)
    fig_height = max(5, num_y_items * 0.25 + 3, min_legend_height)
    figsize_adjusted = (fig_width, fig_height)

    op = pyoncoprint.OncoPrint(df_final)

    fig, axes = op.oncoprint(
        mutation_markers,
        figsize=figsize_adjusted,
        gap=[0.1, 0.1],
        gene_sort_method='unsorted',  # Keep unsorted since we pre-sorted the dataframe
        title="Heatmap of Mutations on All Frequently Occurred Gene Samples",
        sample_sort_method='unsorted',  # Keep unsorted since we pre-sorted the dataframe
        ratio_template="{0:.1%}",
        legend=True,
        topplot=True,
        rightplot=True
    )

    # --- FIX 2: Hug the Grid and Anchor Labels ---
    main_ax = axes[0]

    # Snap X-Axis labels to the grid perfectly without overlapping
    main_ax.tick_params(axis='x', pad=0, labelsize=8)
    plt.setp(main_ax.get_xticklabels(), rotation=45, ha='right', rotation_mode='anchor')

    # Force the grid to lock tightly around the data (Prevents the "narrow line" bug!)
    main_ax.set_xlim(-0.5, num_x_items - 0.5)
    main_ax.set_ylim(-0.5, num_y_items - 0.5)

    # Snap Y-Axis (Left side genes)
    main_ax.tick_params(axis='y', which='major', pad=2, length=0, labelsize=10)
    plt.setp(main_ax.get_yticklabels(), ha='right', va='center')

    # Snap Right-Axis (Count Bar Chart)
    if len(axes) > 1:
        ax_right = axes[1]
        # ha='left' forces text to grow outwards, preventing it from bleeding over the bars
        ax_right.tick_params(axis='y', which='major', pad=2, length=0, labelsize=10)
        plt.setp(ax_right.get_yticklabels(), ha='left', va='center')
        ax_right.tick_params(axis='x', pad=2, rotation=0, labelsize=9)

    fig.patch.set_facecolor('white')

    # Update default PyOncoprint legend title safely
    if len(axes) >= 6:
        legend_ax = axes[5]
        legend_ax.set_yticklabels(['Genetic alterations'])

    # Use ONLY ONE tight_layout call, after all adjustments are made
    fig.tight_layout(rect=[0, 0, 1, 0.95])

    # --- NEW: Generate a unique filename and save ---
    current_time = int(time.time())
    #unique_filename = f"mutation_plot_{current_time}.png"
    unique_filename = f"mutations_{len(gList)}genes_{len(currentSamples)}samples_{current_time}.png"
    filepath = f"static/pics/{unique_filename}"

    # Save perfectly sized web image
    plt.savefig(filepath, bbox_inches='tight', dpi=120)

    # CRITICAL: Close the figure to free up server RAM!
    plt.close()

    return unique_filename


def cnv_plot(gList, currentSamples):
    
    query = """
    SELECT p.sample_id, p.pdx_id, c.gene_symbol, c.cnv_call, c.cnv_copy
    FROM cnv_curated c, pdx_details p
    WHERE c.experiments_pdx_details_id = p.id
    AND c.gene_symbol IN %s
    AND p.pdx_id IN %s
    ORDER BY c.gene_symbol;
    """

    cur = connection.cursor()
    cur.execute(query, (tuple(gList), tuple(currentSamples)))
    results = cur.fetchall()
                
    new_dict = {gene_symbol: {sample_id: None for sample_id in currentSamples} for gene_symbol in gList}
    new_hover_dict = {gene_symbol: {sample_id: None for sample_id in currentSamples} for gene_symbol in gList}
    for row in results: 
        pdx_id = row[1] # pdx id; not sample id
        gene_symbol = row[2]
        cnv_call = row[3].strip()
        cnv_copy = row[4]
        
        if gene_symbol in new_dict:
            gene_dict = new_dict[gene_symbol]
            if pdx_id in gene_dict:
                # If the new value is not None, replace the old value with it; Otherwise just leave it unchanged
                if cnv_call is not None: 
                    gene_dict[pdx_id] = cnv_call 
                    new_hover_dict[gene_symbol][pdx_id] = cnv_copy
            else: # the pdx_id is not always the same as sample id, e.g. sample ID: '373M' pdx ID: '373M' '373M Cx'
                gene_dict[pdx_id] = cnv_call 
                new_hover_dict[gene_symbol][pdx_id] = cnv_copy
    df_call = pd.DataFrame.from_dict(new_dict) 
    df_hover = pd.DataFrame.from_dict(new_hover_dict) 

    df_call_filled = df_call.fillna("No change") 
    df_call_filled = df_call_filled.sort_index(axis=1, ascending=True)
    df_call_filled = df_call_filled.sort_index(axis=0, ascending=False)
    df_hover = df_hover.sort_index(axis=1, ascending=True)
    df_hover = df_hover.sort_index(axis=0, ascending=False)
    
    fig_expression = draw_cnv_fig_call(df_call_filled, df_hover, 810, 810, reversed = False, filename=f"cnv_heatmap_{len(gList)}genes_{len(currentSamples)}samples")
    return fig_expression

_orig_plot = opy.plot
def _plot_times(fig, *args,filename="plot_tool_chart", **kwargs):
    try:
        if hasattr(fig, "update_layout"):
            fig.update_layout(
                font=dict(family="Arial"),
                title_font=dict(family="Arial"),
            )
            fig.update_xaxes(
                title_font=dict(family="Arial"),
                tickfont=dict(family="Arial"),
            )
            fig.update_yaxes(
                title_font=dict(family="Arial"),
                tickfont=dict(family="Arial"),
            )
    except Exception:
        pass
    # --- INJECT FILENAME INTO CONFIG ---
    kwargs.setdefault('include_plotlyjs', True)
    config = kwargs.setdefault('config', {})
    config.setdefault('displaylogo', False)

    image_opts = config.setdefault('toImageButtonOptions', {})
    image_opts['format'] = 'png'
    image_opts['filename'] = filename
    return _orig_plot(fig, *args, **kwargs)
opy.plot = _plot_times
