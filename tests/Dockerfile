ARG BUILDER_IMAGE=ut-build:14.04
FROM ${BUILDER_IMAGE}

COPY . /src
COPY tests/docker-entrypoint.sh /usr/local/bin/ubuntu-tweak-test-suite
RUN chmod 0755 /usr/local/bin/ubuntu-tweak-test-suite

WORKDIR /src
ENTRYPOINT ["/usr/local/bin/ubuntu-tweak-test-suite"]
