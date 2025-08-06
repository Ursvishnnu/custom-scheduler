# Use your already-built local image as the source for the binary
FROM localhost:5000/scheduler-plugins/kube-scheduler:v20250529-v0.31.8-7-g62430e11 AS source

# Explicitly use the amd64 Alpine image in the final stage
FROM alpine:latest

# Copy the kube-scheduler binary from the local image to the new Alpine image
COPY --from=source /bin/kube-scheduler /bin/kube-scheduler

# Add your scheduler config file (ensure it's in the build context)
COPY ./scheduler-config.yaml /home/scheduler-config.yaml

RUN mkdir -p /etc/kubernetes/peaks-power-model

COPY ./peaks-power-model-config.json /etc/kubernetes/peaks-power-model/

WORKDIR /bin
CMD ["kube-scheduler"]
