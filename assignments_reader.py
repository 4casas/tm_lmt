#! python3

import time, os, requests, fitz, pytesseract, textstat, io, re, pandas as pd
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = '/opt/homebrew/bin/tesseract'

headers = {'User-Agent': 'data-fetcher/1.0'}

rate = x

contract_init = re.compile(r"""

    ^.*?FRAME.{0,100}?
    (?=\b(ASSIGNMENT|Assignment|TRANSFER|Transfer|SALE|Sale|PURCHASE|Purchase|AGREEMENT|Agreement|CONTRACT|Contract|BILL|Bill|DEED|Deed)
    \b.{1,500}(?<!\w)(?i:between|by.{0,200}?and|among|whereas|now[^a-zA-Z]{0,2}?therefore|good\ and\ valuable|consideration|receipt\ and\ sufficiency|enter[a-zA-Z]{0,3}?\ into)(?!\w))

""", re.VERBOSE | re.DOTALL)

goodwill = re.compile(r"""

    (?<!\w)             
    (?:goodwill|good[ -]will)
    (?!\w)

""", re.VERBOSE | re.DOTALL)

connectors = re.compile(r"""

    (?:together\ with|along\ with|\band\b|as\ well\ as|\binclud[a-zA-Z]{2,3}?|\binclusive\b)
    .{1,100}?
    (?<!\w)
    (?:goodwill|good[ -]will)
    (?!\w)
    
""", re.IGNORECASE | re.VERBOSE | re.DOTALL)

descriptors = re.compile(r"""

    (\b(?:attendant|appurtenant|accompan|attach|connect|embod|relat|assoc).{1,20}?(?<!\w)(?:goodwill|good[ -]will)(?!\w)
    |
    (?<!\w)(?:goodwill|good[ -]will)(?!\w).{1,200}?\b(?:attendant|appurtenant|accompan|attach|symbolize|connect|embod|relat|assoc))
    
""", re.IGNORECASE | re.VERBOSE | re.DOTALL)


for file in os.listdir('./samples/assign_in'):

    if file == '.DS_Store':
        continue

    url = []
    n_gw = []
    anti_aig = []
    n_words = []
    fk_score = []
    full_text = []

    time.sleep(6000)
    
    sample = pd.read_csv('./samples/assign_in/' + file, low_memory = False, encoding = 'utf-8')
    
    for i in range(0, len(sample)):
        
        rf_id = str(sample.iloc[i, 0])
        rf_id_formatted = rf_id[:4] + '-' + rf_id[4:]
        agr_url = 'https://assignments.uspto.gov/assignments/assignment-tm-' + rf_id_formatted + '.pdf'
    
        try:
        
            time.sleep(rate)
            agr_raw = requests.get(agr_url, headers = headers)
            agr_raw.raise_for_status()

            url.append(agr_url)

            pdf = fitz.open('pdf', agr_raw.content)

            text = ''
        
            for page_num in range(0, len(pdf)):
                
                page = pdf[page_num]
                pix = page.get_pixmap(matrix = fitz.Matrix(3, 3))
                img_data = pix.tobytes('png')
                image = Image.open(io.BytesIO(img_data))
                page_text = pytesseract.image_to_string(image)
                text += page_text + ' '

            text = re.sub(r'\n+', ' ', text)
            
            if 'FRAME' in text:
                
                agr = re.sub(contract_init, '', text, re.DOTALL)
                agr = re.sub(r'(TRADEMARK.{0,40}?FRAME.{0,6})|(RECORDED.{0,12})', '', agr, re.DOTALL)

            else:

                n_gw.append(pd.NA)
                anti_aig.append(pd.NA)
                n_words.append(pd.NA)
                fk_score.append(pd.NA)
                full_text.append(pd.NA)

                continue
            
            if ('COVER SHEET' in agr) or (('RECEIVING PARTY DATA' in agr) and ('CONVEYING PARTY DATA' in agr)) or (agr == re.sub(r'(TRADEMARK.{0,40}?FRAME.{0,6})|(RECORDED.{0,12})', '', text, re.DOTALL)):

                n_gw.append(pd.NA)
                anti_aig.append(pd.NA)
                n_words.append(pd.NA)
                fk_score.append(pd.NA)
                full_text.append(pd.NA)

            else:
                
                n_gw.append(len(goodwill.findall(agr)))
                match1 = len(connectors.findall(agr))
                match2 = len(descriptors.findall(agr))
                anti_aig_present = 1 if (match1 > 0 or match2 > 0) else 0
                anti_aig.append(anti_aig_present)
                n_words.append(len(agr.split()))
                fk_score.append(textstat.flesch_kincaid_grade(agr))
                full_text.append(agr)
        
        except Exception as e:
            print(f"Error: {e}")
            
            url.append(pd.NA)
            n_gw.append(pd.NA)
            anti_aig.append(pd.NA)
            n_words.append(pd.NA)
            fk_score.append(pd.NA)
            full_text.append(pd.NA)
            
    sample['url'] = url
    sample['n_gw'] = n_gw
    sample['anti-aig'] = anti_aig
    sample['n_words'] = n_words
    sample['fk_score'] = fk_score
    sample['full_text'] = full_text

    sample.to_csv('./samples/assign_out/' + file, index = False)
       
print('done')
