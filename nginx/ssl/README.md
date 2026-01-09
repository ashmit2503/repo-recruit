# SSL Certificates Directory

Place your SSL certificates here:

- `certificate.crt` - Your SSL certificate
- `private.key` - Your private key
- `ca_bundle.crt` - Certificate authority bundle (if required)

## For Let's Encrypt (recommended for production)

Use certbot to generate certificates:

```bash
# Install certbot
apt-get install certbot

# Generate certificates
certbot certonly --webroot -w /var/www/html -d yourdomain.com -d www.yourdomain.com

# Certificates will be in /etc/letsencrypt/live/yourdomain.com/
```

## For Development/Testing

You can generate self-signed certificates:

```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout private.key \
  -out certificate.crt \
  -subj "/CN=localhost"
```
