FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    openssh-server sudo ca-certificates curl iproute2 procps less \
 && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash vagrant \
 && echo 'vagrant:vagrant' | chpasswd \
 && echo 'vagrant ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/vagrant \
 && chmod 0440 /etc/sudoers.d/vagrant

COPY vagrant_authorized_keys /home/vagrant/.ssh/authorized_keys
RUN chmod 700 /home/vagrant/.ssh \
 && chmod 600 /home/vagrant/.ssh/authorized_keys \
 && chown -R vagrant:vagrant /home/vagrant/.ssh

RUN mkdir -p /run/sshd \
 && ssh-keygen -A \
 && sed -i 's/^#\?UseDNS.*/UseDNS no/' /etc/ssh/sshd_config

LABEL org.acme.box="acme/ubuntu-ssh" org.acme.version="1.0.0"
EXPOSE 22
CMD ["/usr/sbin/sshd", "-D", "-e"]
