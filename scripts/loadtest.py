"""Read-only load test: python scripts/loadtest.py http://127.0.0.1:8010 200 15   (base-url, concurrent clients, seconds)
Needs: pip install aiohttp, and seeded data (manage.py seed_demo) so tournaments 9 and 10 exist.
Sets X-Forwarded-Proto: https so it can hit a server running production settings directly."""
import asyncio, aiohttp, sys, time, statistics
base, conc, secs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
PATHS=["/api/tournaments/","/api/tournaments/9/","/api/tournaments/9/bracket/","/api/tournaments/10/bracket/","/api/leaderboard/","/api/tournaments/9/prizes/","/api/health/"]
lat=[]; codes={}
async def worker(s,i,end):
    n=i
    while time.time()<end:
        p=PATHS[n%len(PATHS)]; n+=1; t=time.time()
        try:
            async with s.get(base+p,headers={"X-Forwarded-Proto":"https"}) as r:
                await r.read(); codes[r.status]=codes.get(r.status,0)+1
        except Exception as e: codes[type(e).__name__]=codes.get(type(e).__name__,0)+1; continue
        lat.append(time.time()-t)
async def main():
    conn=aiohttp.TCPConnector(limit=0); to=aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(connector=conn,timeout=to) as s:
        end=time.time()+secs; t0=time.time()
        await asyncio.gather(*[worker(s,i,end) for i in range(conc)])
        el=time.time()-t0
    lat.sort(); q=lambda x: lat[int(len(lat)*x)-1]*1000 if lat else 0
    print(f"conc={conc:5d} req/s={len(lat)/el:7.0f} p50={q(.5):6.0f}ms p95={q(.95):7.0f}ms p99={q(.99):7.0f}ms codes={codes}")
asyncio.run(main())
