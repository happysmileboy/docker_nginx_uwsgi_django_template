FROM ubuntu:latest
LABEL authors="jun"

ENTRYPOINT ["top", "-b"]