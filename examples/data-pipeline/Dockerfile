FROM rayproject/ray:2.54.0

# Ensure ray and python are on the PATH regardless of which UID
# OpenShift assigns at runtime (it overrides the image USER).
ENV PATH="/home/ray/anaconda3/bin:${PATH}"

# ── OpenShift compatibility ──
# The base image sets /home/ray to mode 750 (owner=ray, group=users).
# OpenShift's restricted SCC runs the container with an arbitrary UID
# (e.g. 1000750000) in group 0 (root), which cannot traverse /home/ray.
# Fix: assign group 0 to /home/ray and give group the same perms as owner.
# Also open up the anaconda3 tree so the binaries are accessible.
USER root
RUN chgrp -R 0 /home/ray && \
    chmod -R g=u /home/ray && \
    ln -sf /home/ray/anaconda3/bin/ray /usr/local/bin/ray && \
    ln -sf /home/ray/anaconda3/bin/python /usr/local/bin/python
USER 1000

# Install Python dependencies
COPY requirements.txt /home/ray/requirements.txt
RUN pip install --no-cache-dir -r /home/ray/requirements.txt

# Copy application code
COPY app/ /home/ray/app/

# Default working directory
WORKDIR /home/ray
