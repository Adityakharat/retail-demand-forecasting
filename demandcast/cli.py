import argparse,json
from .data import download
from .pipeline import run

def main():
    parser=argparse.ArgumentParser(description="Reproducible retail forecast backtest")
    parser.add_argument('--input',help='UCI workbook or CSV with equivalent columns')
    parser.add_argument('--download',action='store_true',help='Download public source to .cache/')
    parser.add_argument('--output',default='reports')
    parser.add_argument('--top-n',type=int,default=25)
    args=parser.parse_args()
    if args.top_n<1 or args.top_n>100: parser.error('--top-n must be between 1 and 100')
    if not args.input and not args.download: parser.error('Provide --input or --download')
    result=run(args.input or download('.cache'),args.output,args.top_n)
    print(json.dumps(result['test_metrics'],indent=2))
