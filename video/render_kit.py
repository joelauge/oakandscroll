import sys; sys.path.insert(0,'engine')
import render_batch as R
k='video/kit/'
jobs=[(k+'00-debt-free-kit-contents.xlsx','Contents' ,'video/renders/kit/contents.png',40),
      (k+'02-credit-card-payoff-calculator.xlsx','Dashboard','video/renders/kit/cc-dashboard.png',40),
      (k+'03-sinking-funds-tracker.xlsx','Dashboard','video/renders/kit/sf-dashboard.png',40),
      (k+'04-biweekly-paycheck-budget.xlsx','Paycheck Plan','video/renders/kit/pp-plan.png',40),
      (k+'04-biweekly-paycheck-budget.xlsx','Dashboard','video/renders/kit/pp-dashboard.png',40)]
import openpyxl
print(openpyxl.load_workbook(k+'00-debt-free-kit-contents.xlsx',read_only=True).sheetnames)
#print(R.run(jobs,dpi=300))
jobs2=[(k+'00-debt-free-kit-contents.xlsx',s,'video/renders/kit/c-'+s.lower().replace(' ','-')+'.png',40) for s in ['Cash Flow Plan','Money Calendar']]
print(R.run(jobs2,dpi=300))
