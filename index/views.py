from django.shortcuts import render
from matplotlib import pyplot as plt
import matplotlib
matplotlib.rcParams['font.family'] = 'Arial'
from pandas.core.frame import DataFrame
from pdx.models import Pdx, PdxBiomarkers
from clinical.models import Clinical, Patient
from mutations.models import Mutation, CnvCurated
from django.db import connection
import pandas as pd
import pyoncoprint

from collections import Counter
from django.db.models import Count
from functools import reduce

import plotly.express as px
from plotly.offline import plot as _plot
import plotly.graph_objects as go

def plot(fig, *args, **kwargs):
    try:
        fig.update_layout(font=dict(family="Arial"),
                          title_font=dict(family="Arial"))
    except Exception:
        pass
    return _plot(fig, *args, **kwargs)

def apply_times_font(fig):
    """Helper function to apply Arial font to all text elements in a Plotly figure"""
    fig.update_layout(
        font=dict(family="Arial"),
        title_font=dict(family="Arial"),
        xaxis=dict(
            title_font=dict(family="Arial"),
            tickfont=dict(family="Arial")
        ),
        yaxis=dict(
            title_font=dict(family="Arial"),
            tickfont=dict(family="Arial")
        ),
    )
    # Explicitly update axes to ensure font is applied
    fig.update_xaxes(title_font=dict(family="Arial"), tickfont=dict(family="Arial"))
    fig.update_yaxes(title_font=dict(family="Arial"), tickfont=dict(family="Arial"))
    return fig

def source(request):
    return render(request,'index/content/source.html')

def land(request):
    return render(request,'land.html')


def statistics(request):
    pdx_data = Pdx.objects
    host_type_dict = host_type_data(pdx_data)
    graft_site_dict =  graft_site_data(pdx_data)
    fig_ho=host_type_pie(host_type_dict)
    fig_gra=graft_site_pie(graft_site_dict)

    clinical = Clinical.objects
    source_dict = sample_source_data(clinical)
    fig_sam=sample_source_pie(source_dict)
    site_dict=sample_site_data(clinical)
    fig_bar=sample_site_bar(site_dict)
    treatment_dict=treatment_prior_data(clinical)
    fig_tre=treatment_prior_bar(treatment_dict)

    pathology_dict=pathology_data(clinical)
    fig_pat=pathology_pie(pathology_dict)
    
    geneList=["AR", "TP53", "RB1", "ASCL1","KLK2","KLK3","CHGA","SYP",
                        "FOLH1","MYC","CHD7","EZH2","PTEN","CDH1","PIK3CB","BRAF","BRCA2",
                        "SPOP","AKT1","ATM","FOXA1","APC", "PIK3CA","CDK12"]
    cnv_info = CnvCurated.objects.filter(gene_symbol__in=geneList).values()
    cnv_fig = cnv_call_fig(cnv_info, geneList) 
    mutation_info = Mutation.objects.filter(gene_symbol__in=geneList).values()
    mutation_fig = mut_fig_complete(mutation_info, geneList)
    
    model_counts = {
        'PDX': pdx_data.count(),
        'Tumour Sample': clinical.count(),
        'Patient': Patient.objects.count(),
    }
    fig_model_counts = model_counts_plot(model_counts)
    context={
        'fig_ho':fig_ho,
        'fig_gra':fig_gra,
        'fig_sam':fig_sam,
        'fig_bar':fig_bar,
        'fig_tre':fig_tre,
        'fig_pat':fig_pat,
        'host_type_dict':host_type_dict,
        'graft_site_dict':graft_site_dict,
        'source_dict':source_dict,
        'site_dict':site_dict,
        'treatment_dict':treatment_dict,
        'cnv_fig': cnv_fig,
        'mutation_fig': mutation_fig,
        'model_counts':model_counts,
        'fig_model_counts':fig_model_counts,
    }
    return render(request,'index/content/statistics.html',context)


def index(request):
    pdx_data = Pdx.objects
    host_type_dict = host_type_data(pdx_data)
    
    graft_site_dict =  graft_site_data(pdx_data)
    fig_ho=host_type_pie(host_type_dict)
    fig_gra=graft_site_pie(graft_site_dict)

    clinical = Clinical.objects
    source_dict = sample_source_data(clinical)
    fig_sam=sample_source_pie(source_dict)
    site_dict=sample_site_data(clinical)
    fig_bar=sample_site_bar(site_dict)
    treatment_dict=treatment_prior_data(clinical)
    fig_tre=treatment_prior_bar(treatment_dict)

    pathology_dict=pathology_data(clinical)

    context={
        'fig_ho':fig_ho,
        'fig_gra':fig_gra,
        'fig_sam':fig_sam,
        'fig_bar':fig_bar,
        'fig_tre':fig_tre,
        'host_type_dict':host_type_dict,
        'graft_site_dict':graft_site_dict,
        'source_dict':source_dict,
        'site_dict':site_dict,
        'treatment_dict':treatment_dict,
        'pathology_dict':pathology_dict,
    }
    return render(request,'index/content/about.html',context)


'''test'''

def pathology_data(clinical):
    pathology_list=list(clinical.exclude(pathology_tumor_diagnosis=None).values_list('pathology_tumor_diagnosis', flat=True))
    pathology_dict = dict(Counter(pathology_list).most_common())
    return pathology_dict

def pathology_pie(pathology_dict):
    fig=px.pie(values=pathology_dict.values(), names=pathology_dict.keys(),color_discrete_sequence=["#DDAA33","#BB5566","#004488"])
    fig = apply_times_font(fig)
    fig_pat = plot(fig,output_type='div')
    return fig_pat

def model_counts_plot(model_counts):
    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=list(model_counts.keys()), 
        y=list(model_counts.values()),  
        marker=dict(color='#0077BB'),  
    ))

    fig.update_layout(
        title='Sample Collections',
        xaxis_title='Sample details ',
        yaxis_title='Count',
    )
    fig = apply_times_font(fig)
    fig = plot(fig,output_type='div')
    return fig

def host_type_data(pdx_data):
    # Filter out entries with null pdx_host_type
    host_type_list = list(pdx_data.exclude(pdx_host_type=None).values_list('pdx_host_type', flat=True))
    host_type_dict = dict(Counter(host_type_list).most_common())
    
    return host_type_dict


def host_type_pie(host_type_dict):
    fig=px.pie(values=host_type_dict.values(), names=host_type_dict.keys(),color_discrete_sequence=["#DDAA33","#BB5566","#004488","#EE7733","#33BBEE"])
    fig = apply_times_font(fig)
    fig_ho = plot(fig,output_type='div')

    return fig_ho

def graft_site_data(pdx_data): 
    # Filter out entries with null graft site
    graft_site_list= list(pdx_data.exclude(pdx_graft_site=None).values_list('pdx_graft_site', flat=True))
    graft_site_dict = dict(Counter(graft_site_list).most_common())
    return graft_site_dict

def graft_site_pie(graft_site_dict):
    fig=px.pie(values=graft_site_dict.values(), names=graft_site_dict.keys(),color_discrete_sequence=["#EE7733","#009988"])
    fig = apply_times_font(fig)
    fig_gra = plot(fig,output_type='div')
    return fig_gra

'''
    sample_source_data() returns the dictionary for sample_source: count
    pir/donut chart 
'''
"""
def sample_source_data(clinical):
    source_list= list(clinical.exclude(sample_source=None).values_list('sample_source', flat=True))
    source_dict = dict(Counter(source_list).most_common())
    return source_dict
"""
def sample_source_data(clinical):
    # 1. Get the raw list from the database
    raw_list = list(clinical.exclude(sample_source=None).values_list('sample_source', flat=True))
    # 2. Clean the strings: remove invisible spaces and capitalize the first letter
    clean_list = [str(source).strip() for source in raw_list]
    # 3. Count the newly cleaned list
    source_dict = dict(Counter(clean_list).most_common())
    return source_dict

def sample_source_pie(source_dict):
    df= DataFrame(source_dict.items(),columns=["Sample Source","Count"])
    fig = px.pie(df, names='Sample Source', values='Count', labels=dict(color="Place"),color_discrete_sequence=px.colors.qualitative.Dark24)
    fig = apply_times_font(fig)
    fig_sam = plot(fig,output_type='div')
    return fig_sam

'''
    sample_site_data
    1. The brain & lumph node is selected 
        list_brain= ['brain','right temporal fossa','front-parietal lobe','left lateral cerebellum','right posterior temporal lobe','right thalamus']
        list_lumph = [ contains "lymph node" ]

    2. Bar chart 
    
'''

def sample_site_data(clinical):
    site_list= list(clinical.exclude(sample_site=None).values_list('sample_site', flat=True))
    list_brain= ['Brain','Right temporal fossa','Front-parietal lobe','Left lateral cerebellum','Right posterior temporal lobe','Right thalamus']

    for idx, site in enumerate(site_list):
        if site:
            if site in list_brain:
                site_list[idx] = "Brain"
            elif "lymph node" in site.lower():
                site_list[idx] = "Lymph node"
            else:
                site_list[idx] = site.title()

    site_dict = dict(Counter(site_list).most_common())
    return site_dict

def sample_site_bar(site_dict):  
    df= DataFrame(site_dict.items(),columns=["Sample Site","Count"])
    fig = px.bar(df,x="Sample Site", y='Count',color_discrete_sequence=["#0077BB"])
    fig.update_layout(xaxis=dict(tickmode='linear',tickangle=45))
    fig = apply_times_font(fig)
    fig_bar = plot(fig,output_type='div')
    return fig_bar


'''
    Treatment Prior
    1. split the combined treatment by ","; make them in one list;
'''

def treatment_prior_data(clinical): 
    # Get a flat list of treatments prior to specimen collection, excluding null values
    treatment_list= list(clinical.exclude(treatment_prior_to_specimen_collection=None).values_list('treatment_prior_to_specimen_collection', flat=True))

    # Split each treatment string by ', ' and flatten the list
    if treatment_list:
        ls = reduce(lambda x, y: x + y, [treatments.split(", ") for treatments in treatment_list])
    else:
        ls = []  # Empty list when no treatment data exists
    # Process each treatment: capitalize if not 'ADT', set empty strings to None
    for idx, treatment in enumerate(ls):
        if treatment == '' or treatment is None:  # If the treatment is an empty string, set it to 'None'
            ls.pop(idx)
        elif treatment[0].islower():  # If treatment is not 'ADT' and starts with a lowercase letter, capitalize it
            ls[idx] = treatment.capitalize()

    # Create a dictionary of treatment counts, ordered by frequency
    treatment_dict = dict(Counter(ls).most_common())
    return treatment_dict

def treatment_prior_bar(treatment_dict):
    df= DataFrame(treatment_dict.items(),columns=["Treatment Prior","Count"])
    fig = px.bar(df, x='Treatment Prior', y='Count',color_discrete_sequence=["#0077BB"])
    fig.update_layout(xaxis=dict(tickmode='linear',tickangle=45))
    fig = apply_times_font(fig)
    fig_tre = plot(fig,output_type='div')
    return fig_tre


def cnv_call_fig(cnv_info, geneList):
    if len(cnv_info) == 0:
        return
    
    # To get all existed Pdx IDs
    sqlcomm = "select distinct(pdx_id) from pdx_details;" 
    cur = connection.cursor()
    cur.execute(sqlcomm)
    row_tuple = cur.fetchall()
    ls0 = [row[0] for row in row_tuple]
    
    # Create a dict of cnv call on all genes and samples 
    gene_cnvcalls_dict = {gene_symbol: {pdx_id: None for pdx_id in ls0} for gene_symbol in geneList}

    for item in cnv_info:
        pdx_bio_id = item['experiments_pdx_details_id']
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()
        pdx_id = biomaker.pdx.pdx_id
        gene_symbol = item['gene_symbol']
        if gene_symbol in gene_cnvcalls_dict:
            if pdx_id in gene_cnvcalls_dict[gene_symbol]:
                gene_cnvcalls_dict[gene_symbol][pdx_id] = item['cnv_call'].strip()
                
    df_call = pd.DataFrame.from_dict(gene_cnvcalls_dict)
    
    df_call_filled = df_call.fillna("No change") 
    replace_dict = {
        "homdel": "Homdel",
        "loss": "Loss",
        "gain": "Gain",
        "gain-high": "Gain-High"
    }

    df_call_filled.replace(replace_dict, inplace=True)
    df_call_filled = df_call_filled.sort_index(axis=1, ascending=False) # Formatting the order of display
    
    value_map = {"No change": 0, "Homdel": 1, "Loss": 2, "Gain": 3, "Gain-High": 4, "GSR": 5} # Map the Call type into values to make it heatmap
    numeric_df_call = df_call_filled.apply(lambda col: col.map(value_map))

    
    numeric_df_call = numeric_df_call.T # Reverse the X,Y axis
    hover_df = df_call_filled.T # Used as hover text
    
    # Fixed colorbar --  # Used in bigger heatmap
    bvals = [0, 1, 2, 3, 4, 5, 6]
    #colors = ['rgb(78, 75, 75)', 'rgb(211, 95, 183)', 'rgb(64, 176, 166)', 'rgb(212, 17, 89)', 'rgb(230, 98, 24)', 'rgb(135, 206, 250)']
    colors = [
    'rgb(120,120,120)',   # gray
    'rgb(204,121,167)',   # purple/pink
    'rgb(0,114,178)',     # blue
    'rgb(213,94,0)',      # vermillion
    'rgb(230,159,0)',     # orange
    'rgb(86,180,233)'     # sky blue
    ]

    dcolorsc = discrete_colorscale(bvals, colors)
    tickvals = [0.3,1.2,2,2.8,3.7,4.6] # Fix the location of labels of legend
    ticktext = ["No change", "Homdel", "Loss", "Gain", "Gain-High", "GSR"]
    
    fig = go.Figure(data= go.Heatmap(
                        z = numeric_df_call.values.tolist(),  x = numeric_df_call.columns.tolist() , y = numeric_df_call.index,  
                        customdata = hover_df,
                        hovertemplate='PDX ID: %{x}<br>Gene Symbol: %{y}<br>CNV Call Type: %{customdata}',
                        colorscale = dcolorsc, 
                        colorbar = dict(thickness = 25, tickvals = tickvals, ticktext = ticktext,
                                        tickfont = dict(size = 10), ticklen = 0.5, len = 120, lenmode = 'pixels', # color bar asthetics..
                                        #len = 0.3, orientation = 'h',  xanchor = 'right', xpad = 10
                                        ),
                        name='', showscale=True,  ygap=1, xgap = 1, 
                        # hovertext=hover_text_call, hoverinfo="text",
                        )
                    )
    
    fig.update_layout(
        #xaxis_title="Gene", yaxis_title="Sample ID",
        title="Overview of copy-number alterations",
        #width = 850,
        height = 480, 
        plot_bgcolor='white',
        xaxis=dict(tickmode='auto',tickangle = 45, tickfont = dict(size=10, family="Arial"), automargin=True, ticklen = 0.3, tickwidth = 0.1), # changed the tick length, size
        yaxis=dict(tickmode='auto',tickfont = dict(size=9, family="Arial"), ticklen = 0.3, tickwidth = 0.1), # change the size to 9
        ) 
    fig.update_yaxes(showgrid=False) 
    fig = apply_times_font(fig)
    
    #fig_expression = plot(fig,output_type='div')
    #fig.write_image('cnv_plot_2.png')
     # --- FIX 2: HIGH RESOLUTION (DPI) DOWNLOAD SETTINGS ---
    custom_config = {
        'responsive': True, # Keeps our dashboard grid perfectly sized
        'toImageButtonOptions': {
            'format': 'png', # The file format
            'filename': 'CNV_Heatmap_HighRes', # Default file name when downloaded
            'scale': 3 # This multiplies the pixel density (Scale 3 = excellent print quality)
        }
    }
    # CRITICAL FIX: Added config={'responsive': True}
    # This tells Plotly to listen to the browser window and automatically resize the chart
    # to fit perfectly inside your Bootstrap card or chart-wrapper!
    fig_expression = plot(fig, output_type='div', config=custom_config)

    return fig_expression

def discrete_colorscale(bvals, colors):
    """
    Function achieved from: https://chart-studio.plotly.com/~empet/15229/heatmap-with-a-discrete-colorscale/#/
    bvals - list of values bounding intervals/ranges of interest; colors - list of rgb or hex colorcodes 
    returns the plotly discrete colorscale
    """
    if len(bvals) != len(colors)+1:
        raise ValueError('len(boundary values) should be equal to  len(colors)+1')
    bvals = sorted(bvals)     
    nvals = [(v-bvals[0])/(bvals[-1]-bvals[0]) for v in bvals]  #normalized values
    dcolorscale = [] #discrete colorscale
    for k in range(len(colors)):
        dcolorscale.extend([[nvals[k], colors[k]], [nvals[k+1], colors[k]]])
    return dcolorscale 



    

def mut_fig_complete(mut_info, geneList):
    if len(mut_info) == 0:
        return
    """ commented by SK see below updated clean values
    mutation_markers_origin = {
        "missense_variant": dict(marker="fill", color="#D41159", zindex=1),
        "stop_gained": dict(marker="fill", color="#E66218", linewidth = 0.6, zindex=0),
        "frameshift_variant": dict(marker="fill", color="#40B0A6", zindex=1),
        "splice_donor_variant": dict(marker="fill", color="#BB7426", width = 0.6, height=0.5, linewidth = 0.6, zindex=2),
        "missense(splice_region) variant": dict(marker="fill", color="#D35FB7", linewidth = 0.6, zindex=0), # "missense_variant,splice_region_variant"
        "splice_acceptor_variant": dict(marker="fill", color="#99D8C9", linewidth = 0.6, zindex=0),
        "frameshift(splice_region) variant)": dict(marker="fill", color="#AE2801",width = 0.6, height=0.5, linewidth=0.6, zindex=3), # "frameshift_variant,splice_region_variant"
        "inframe insertion(splice_region variant)": dict(marker="fill", color="lime", width = 0.6, height=0.5, linewidth = 0.6, zindex=2), # "inframe_insertion,splice_region_variant"
        "inframe_insertion": dict(marker="fill", color="#739869", width = 0.6, height=0.5, linewidth=0.6, zindex=2),
        "start_lost": dict(marker="fill", color="#1E88E5", linewidth = 0.6, height=0.5, zindex=0),
        "inframe_deletion": dict(marker="fill", color="#DEB527", linewidth = 0.6, height=0.5, zindex=0),
        "splice_donor(non_code_transcript) variant": dict(marker="fill", color="#989A41", linewidth = 0.6, height=0.5, zindex=0), # "splice_donor_variant,non_coding_transcript_variant"
        "stop_lost": dict(marker="fill", color="#006CD1", height=0.5, zindex=2),
        "GSR": dict(marker="fill", color="#FF6B9D", linewidth = 0.6, height=0.5, zindex=0),
    }
    """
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


    
    sqlcomm = "select distinct(pdx_id) from pdx_details;" 
    cur = connection.cursor()
    cur.execute(sqlcomm)
    row_tuple = cur.fetchall()
    ls0 = [row[0] for row in row_tuple]

    gene_mut_dict = {gene_symbol: {pdx_id: None for pdx_id in ls0} for gene_symbol in geneList}
    """ commented by SK 
    conse_map = {"missense_variant,splice_region_variant": "missense(splice_region) variant",
                 "frameshift_variant,splice_region_variant": "frameshift(splice_region) variant)",
                 "inframe_insertion,splice_region_variant": "inframe insertion(splice_region variant)",
                 "splice_donor_variant,non_coding_transcript_variant":"splice_donor(non_code_transcript) variant"
                 }
    """
    # Map consequence values to standardized, CLEAN names
    conse_map = {
        "missense_variant,splice_region_variant": "Missense(splice region) variant",
        "frameshift_variant,splice_region_variant": "Frameshift(splice region) variant",
        "inframe_insertion,splice_region_variant": "Inframe insertion(splice region variant)",
        "splice_donor_variant,non_coding_transcript_variant": "Splice donor(non code transcript) variant"
    }

    
    occurred_mutation_list = set()
    for item in mut_info:
        pdx_bio_id = item['experiments_pdx_details_id']
        biomakers = PdxBiomarkers.objects.filter(id=pdx_bio_id)
        biomaker = biomakers.get()
        pdx_id = biomaker.pdx.pdx_id = biomaker.pdx.pdx_id
        
        gene_symbol = item['gene_symbol']
        if gene_symbol in gene_mut_dict:
            if pdx_id in gene_mut_dict[gene_symbol]:
                conse_value = item['consequence']
                # --- NEW FIX: Clean the strings immediately ---
                # 1. Map explicit combinations first
                if conse_value in conse_map:
                    conse_value = conse_map[conse_value]
                # 2. Scrub underscores and capitalize all other basic values
                elif conse_value:
                    parts = str(conse_value).split(',')
                    clean_parts = []
                    for p in parts:
                        p = p.strip().replace('_', ' ')
                        clean_p = p[0].upper() + p[1:] if len(p) > 0 else p
                        clean_parts.append(clean_p)
                    # Use ';' here if you are applying the single-color combination fix!
                    conse_value = ','.join(clean_parts)
                # ----------------------------------------------
                # Now that conse_value is clean (e.g., "Missense variant"),
                # it will successfully find the match in the dictionary!
                if conse_value in mutation_markers_origin:
                    occurred_mutation_list.add(conse_value)
                if conse_value is not None: # If new one is None, don't change
                    if gene_mut_dict[gene_symbol][pdx_id] is None: # If original one is None, the new one will be the new value
                        gene_mut_dict[gene_symbol][pdx_id] = conse_value
                    else: # Join if not None
                        if gene_mut_dict[gene_symbol][pdx_id] != conse_value: # If new one is not the same as original one, join it
                            gene_mut_dict[gene_symbol][pdx_id] = gene_mut_dict[gene_symbol][pdx_id] + ',' + conse_value
            

    df_mut = pd.DataFrame.from_dict(gene_mut_dict)
    
    # Marker for occurred variant types
    mutation_markers = {key: mutation_markers_origin[key] for key in occurred_mutation_list if key in mutation_markers_origin}
    
    df_final = df_mut.T
    op = pyoncoprint.OncoPrint(df_final)  
    fig, axes = op.oncoprint(mutation_markers, figsize=[20, 12], gap=[0.1, 0.1], gene_sort_method='default', 
                             sample_sort_method='unsorted',title="Heatmap of Mutations on All frequently occurred Gene Samples", 
                             ratio_template="{0:.1%}", legend = True, topplot = True, rightplot = True) 
    # --- NEW FIX: Force the Legend Title to be Capitalized ---
    # PyOncoprint puts the default "Genetic alterations" text on axis 5's y-tick labels
    if len(axes) >= 6:
        legend_ax = axes[5]
        legend_ax.set_yticklabels(['Genetic Alterations'])
    # ---------------------------------------------------------
    fig.patch.set_facecolor('white')
    
    plt.savefig("static/pics/statistics_mutation.png")
    # CRITICAL:  close the figure after saving so your server RAM doesn't max out!
    #import matplotlib.pyplot as plt
    plt.close(fig)
    return None
