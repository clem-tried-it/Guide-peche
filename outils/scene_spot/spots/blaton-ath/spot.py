"""Rassemble ce qui est propre au spot (spot.json) : phrases, lieux mesurés, exemple de lecture."""
import json, numpy as np
from PIL import Image
R='/home/claude/travail/rik/'; m=json.load(open(R+'cache/meta.json')); L=json.load(open(R+'lieux.json')); mes=json.load(open(R+'cache/lieux_mesures.json'))
b=np.array(Image.open(R+'site/bed.png')).astype(int); h=(b[...,0]*256+b[...,1])/m['scale']-m['shift']
i,j=650,630; assert b[j,i,2]>127; prof=-h[j,i]; ex={'i':i,'j':j,'prof':round(prof,3),'ecart':round((m['water']-m['usual'])-prof,3)}      # une maille du haut-fond
niv=json.load(open(R+'cache/niveau_par_canal.json')); print({k:round(float(np.median(v)),2) for k,v in niv.items()})
s={'eau':'canal','lieux':L,'exemple':ex,
'recherche':"Canal bed where the Blaton–Ath canal joins the Nimy–Blaton–Péronnes canal, built from the Service public de Wallonie bathymetry survey, one point every 50 cm. A home screen offers a guide, the fishing rules and two views: a zoomable map of depth differences with a section from bank to bank and contour lines, and a 3D scene of the bed to dive into, drain, or watch as an automatic tour. Dark aerial photo, blue and red depth map; bathymetry viewer, depth chart, relief model.",
'mots':{
 'en':{'homeLead':"Science & Pêche, a fishing-spot analysis tool. This page shows the bed of the Blaton–Ath canal where it joins the Nimy–Blaton–Péronnes canal, and the fishing rules, on a map and in 3D. No flow is measured on this canal, so no current is shown. Pick a view.",
  'homeMap':"Depth differences seen from above, contour lines, and a section from bank to bank.",
  'waterMore':"In this frame the two canals are at the same level.",
  'guideLead':"It covers the junction of the Blaton–Ath canal and the Nimy–Blaton–Péronnes canal, in Blaton. Before you reach the water, it shows what the bed is like: the channel, its edges, the shallows, the depth in front of you. No flow is measured on this canal, so the page shows no current.",
  'reglIci':"<b>On this canal</b>: in the frame of this page, the map of the Service public de Wallonie allows fishing, except from the top of bridges and footbridges. For fishing at night, it reads “carp allowed”.",'reglDate':'23 December 2026'},
 'fr':{'homeLead':"Science & Pêche, outil d'analyse de poste. Cette page montre le fond du canal Blaton-Ath à sa jonction avec le canal Nimy-Blaton-Péronnes, et la réglementation, sur une carte et en 3D. Aucun débit n'est mesuré sur ce canal : le courant n'est donc pas montré. Choisissez une vue.",
  'homeMap':"Les écarts de profondeur vus du dessus, les lignes de niveau, et une coupe d'une rive à l'autre.",
  'waterMore':"Dans ce cadre, les deux canaux sont au même niveau.",
  'guideLead':"Elle couvre la jonction du canal Blaton-Ath et du canal Nimy-Blaton-Péronnes, à Blaton. Avant d'arriver au bord de l'eau, elle montre comment est le fond&nbsp;: le chenal, ses bords, les hauts-fonds, la profondeur devant vous. Aucun débit n'est mesuré sur ce canal&nbsp;: la page ne montre donc pas de courant.",
  'reglIci':"<b>Sur ce canal</b>&nbsp;: dans le cadre de cette page, la carte du Service public de Wallonie autorise la pêche, sauf du haut des ponts et passerelles. Pour la pêche de nuit, elle indique «&nbsp;carpe autorisée&nbsp;».",'reglDate':'23&nbsp;décembre 2026'}}}
json.dump(s,open(R+'spot.json','w'),ensure_ascii=False,indent=1); print('recherche',len(s['recherche']),'caractères ; exemple',ex)
