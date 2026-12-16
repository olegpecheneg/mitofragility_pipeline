FROM python:3.12.16-slim-bookworm@sha256:1475c4f5b6bcb7d35e57661d6f5d7429ec4041275633c15f2b49350ac898276d
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MPLBACKEND=Agg MPLCONFIGDIR=/tmp/matplotlib OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /app
COPY DataPreparing/requirements.txt DataPreparing/requirements.txt
RUN python -m pip install --no-cache-dir --no-compile --require-hashes --only-binary=:all: -r DataPreparing/requirements.txt \
    && python -m pip check
COPY DataPreparing/ DataPreparing/
COPY MitoFragilityScore/ MitoFragilityScore/
COPY pipeline.py diid.py ./
COPY tests/ tests/
RUN mkdir -p /output /input && chown 10001:10001 /output
USER 10001:10001
RUN python -c "import RNA, Bio, plotly, scipy, statsmodels, openpyxl" && python -m unittest discover -s tests
ENTRYPOINT ["python", "/app/pipeline.py"]
CMD ["--input", "/app/MitoFragilityScore/Individuals", "--output", "/output"]
