# How to run the benchmark
## installation
1. create a virtual environment & activate it
```bash
conda create -n MD_benchmark python=3.10
conda activate MD_benchmark
```
2. Download the code
```bash
git clone ...
cd ...
```
3. Install the requirements
```bash
pip install -r requirements.txt
```

## run the benchmark
### LLM api key and server configuration
Before running the benchmark, you need to set the LLM api key in scripts/config.py

### run the benchmark
```bash
python run_benchmark_tests.py
```

## task details
can be found in [task.md](task.md)

