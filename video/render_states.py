import sys, os
sys.path.insert(0, 'engine')
import render_batch as R, openpyxl
SHEETS = ['Start Here','Dashboard','Debts','Payment Log','Payoff Plan','Plan vs Actual','Scenarios','Lump Sums','Statement Checks','Rate Changes']
def jobs_for(xlsx, tag, sheets=SHEETS, rows=40):
    return [(xlsx, s, f'video/renders/{tag}/{s.lower().replace(" ","-")}.png', 60 if s in ('Start Here',) else rows) for s in sheets]
jobs = jobs_for('video/states/base.xlsx','base') + jobs_for('video/states/lump2400.xlsx','lump', ['Dashboard','Payment Log','Plan vs Actual']) \
     + jobs_for('templates/debt-payoff-tracker-canada.xlsx','ca', ['Dashboard','Debts'])
print(R.run(jobs, dpi=300))
