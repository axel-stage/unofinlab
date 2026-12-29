FROM apache/airflow:slim-3.1.0

USER root

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    vim \
    unzip \
    git \
  && apt-get autoremove -yqq --purge \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

USER airflow

WORKDIR /opt/airflow

COPY requirements.txt .

RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

RUN rm requirements.txt