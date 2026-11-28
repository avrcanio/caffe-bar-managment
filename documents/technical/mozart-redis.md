# Mozartov Redis za Celery

Mozartov web, Celery worker i beat koriste `redis://redis:6379/0` na Docker mreži `celery_net`. Redis nije objavljen na host portu. Podaci se čuvaju u Compose volumenu `redis_data`, uz AOF i `appendfsync everysec`; pri naglom prekidu može se izgubiti do otprilike jedne sekunde zapisa. Volumen ne brisati pri restartu ili nadogradnji.

Redis odbija nove zapise kad dosegne 384 MiB (`noeviction`); limit kontejnera je 512 MiB. Healthcheck prijavljuje `unhealthy` pri najmanje 90% Redisova limita ili neuspjelom PING-u. Docker health status sam po sebi ne šalje obavijest: postojeći sustav nadzora treba pretplatiti na promjenu zdravlja kontejnera i Redisove pogreške upisa. Provjera: `docker compose ps redis` i `docker inspect mozzart-redis --format '{{.State.Health.Status}}'`.

## Povratak na zajednički Redis

Povratak zahtijeva kontrolirani prekid: zaustaviti Mozartov beat i web, provjeriti aktivne, rezervirane i odgođene zadatke te pričekati dovršetak workera. Provjeriti da Mozartov red u novom Redisu nema poruka; ako ima poruka koje nije moguće sigurno dovršiti, zaustaviti postupak i ne brisati volumen. Zaustaviti worker, vratiti obje Celery Redis adrese za web, worker i beat na prethodne adrese te ponovno stvoriti ta tri servisa. Ne brisati podatke ni redove zajedničkog Redisa. Rezultati nastali na jednom brokeru nisu automatski dostupni na drugome; Redis volumen ostaje sačuvan za naknadni oporavak.
