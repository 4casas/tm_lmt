#! python3

import time, os, requests, fitz, pytesseract, textstat, io, re, pandas as pd
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = '/opt/homebrew/bin/tesseract'

headers = {'User-Agent': 'data-fetcher/1.0'}

rate = x

contract_init = re.compile(r"""

    ^.*?FRAME.{0,100}?
    (?=\b(EXCLUS\w*|Exclus\w*|LICENS\w*|Licens\w*|AGREEMENT|Agreement|CONTRACT|Contract|BILL|Bill|DEED|Deed)
    \b.{1,500}(?<!\w)(?i:between|by.{0,200}?and|among|whereas|now[^a-zA-Z]{0,2}?therefore|good\ and\ valuable|consideration|receipt\ and\ sufficiency|enter[a-zA-Z]{0,3}?\ into)(?!\w))

""", re.VERBOSE | re.DOTALL)

control = re.compile(r"""

    (?:\bquality\b.{0,50}?\bcontrol\w*\b)|(?:\bcontrol\w*\b.{0,75}?\bquality\b)

""", re.IGNORECASE | re.VERBOSE | re.DOTALL)

standards = re.compile(r"""

    (?:\b(?:quality|brand\w*)\b.{0,25}?\b(?:standard\w?|guideline\w?|manual\w?)\b)|(?:\b(?:standard\w?|guideline\w?|manual\w?)\b.{0,25}?\b(?:quality|brand\w*)\b)
    
""", re.IGNORECASE | re.VERBOSE | re.DOTALL)

monitoring = re.compile(r"""

    (?:\b(?:inspect|monitor|approv)\w*\b.{0,75}?\b(?:quality|good\w?|service\w?|material\w?|product\w?)\b)
    |
    (?:\b(?:quality|good\w?|service\w?|material\w?|product\w?)\b.{0,25}?\b(?:inspect|monitor|approv)\w*\b)
    
""", re.IGNORECASE | re.VERBOSE | re.DOTALL)


for file in os.listdir('./samples/uspto_license_in/'):
    
    if file == '.DS_Store':
        continue

    url = []
    n_qc_narrow = []
    n_qc = []
    qc_yn = []
    n_words = []
    fk_score = []
    full_text = []
    
    sample = pd.read_csv('./samples/uspto_license_in/' + file, low_memory = False, encoding = 'utf-8')
    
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
                text += page_text + " "

            text = re.sub(r'\n+', ' ', text)

            if 'FRAME' in text:
                
                agr = re.sub(contract_init, '', text, re.DOTALL)
                agr = re.sub(r'(TRADEMARK.{0,40}?FRAME.{0,6})|(RECORDED.{0,12})', '', agr, re.DOTALL)

            else:

                n_qc.append(pd.NA)
                n_qc_narrow.append(pd.NA)
                qc_yn.append(pd.NA)
                n_words.append(pd.NA)
                fk_score.append(pd.NA)
                full_text.append(pd.NA)

                continue
            
            if ('COVER SHEET' in agr) or (('RECEIVING PARTY DATA' in agr) and ('CONVEYING PARTY DATA' in agr)) or (agr == re.sub(r'(TRADEMARK.{0,40}?FRAME.{0,6})|(RECORDED.{0,12})', '', text, re.DOTALL)):

                n_qc.append(pd.NA)
                n_qc_narrow.append(pd.NA)
                qc_yn.append(pd.NA)
                n_words.append(pd.NA)
                fk_score.append(pd.NA)
                full_text.append(pd.NA)
                
            else:
                
                match1 = len(control.findall(agr))
                match2 = len(standards.findall(agr))
                match3 = len(monitoring.findall(agr))

                n_qc_narrow.append(match1)
                
                n_qc.append(match1 + match2 + match3)

                qc_yn_present = 1 if (match1 > 0 or match2 > 0 or match3 > 0) else 0
                qc_yn.append(qc_yn_present)

                n_words.append(len(agr.split()))
                fk_score.append(textstat.flesch_kincaid_grade(agr))
                full_text.append(agr)
        
        except Exception as e:
            print(f"Error: {e}")
            
            url.append(pd.NA)
            n_qc_narrow.append(pd.NA)
            n_qc.append(pd.NA)
            qc_yn.append(pd.NA)
            n_words.append(pd.NA)
            fk_score.append(pd.NA)
            full_text.append(pd.NA)
            
    sample['url'] = url
    sample['n_qc_narrow'] = n_qc_narrow
    sample['n_qc'] = n_qc
    sample['qc_yn'] = qc_yn
    sample['n_words'] = n_words
    sample['fk_score'] = fk_score
    sample['full_text'] = full_text

    sample.to_csv('./samples/uspto_license_out/' + file, index = False)
       
print('done')
