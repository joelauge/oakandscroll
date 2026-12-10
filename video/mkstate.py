"""Make workbook states for the walkthrough: copy the tracker, apply edits, recalc with LibreOffice, read KPIs."""
import sys, os, json, shutil, datetime, tempfile
sys.path.insert(0, 'engine')
import openpyxl, verify
SRC = 'templates/debt-payoff-tracker.xlsx'
OUT = 'video/states'

def make(name, edits, src=SRC):
    wb = openpyxl.load_workbook(src)
    for sheet, cell, val in edits:
        wb[sheet][cell] = val
    p = os.path.join(OUT, name + '.xlsx'); wb.save(p)
    tmp = tempfile.mkdtemp()
    verify.lo_convert([p], tmp, fmt='xlsx')
    shutil.move(os.path.join(tmp, name + '.xlsx'), p)
    return p

def kpis(p):
    wb = openpyxl.load_workbook(p, data_only=True); d = wb['Dashboard']
    return {k: d[c].value for k, c in [('free','B7'),('plan','E7'),('ahead','G7'),('owed','I7'),('cleared','K7'),('paid','B10'),('pct','D10'),('int_sofar','E10'),('int_tocome','G10'),('pay','I10'),('focus','K10')]}

if __name__ == '__main__':
    states = {
      'base': [],
      'extra400': [('Payment Log','B17',datetime.datetime(2027,1,14)),('Payment Log','C17','Visa'),('Payment Log','D17',400),('Payment Log','E17','Extra'),('Payment Log','F17','Side job')],
      'lump2400': [('Payment Log','B17',datetime.datetime(2027,1,14)),('Payment Log','C17','Visa'),('Payment Log','D17',2400),('Payment Log','E17','Lump sum'),('Payment Log','F17','Tax refund came early')],
      'avalanche': [('Debts','C8','Avalanche')],
      'extra400m': [('Debts','C9',400)],
    }
    for n, e in states.items():
        print(n, kpis(make(n, e)))
