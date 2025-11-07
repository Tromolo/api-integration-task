#!/bin/bash

docker-compose stop flask-api listener

docker-compose rm -f flask-api listener

docker-compose build --no-cache flask-api listener

docker-compose up -d flask-api listener
