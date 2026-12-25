"""Keep CPU use below the available cores on this shared workstation."""
import pilot_cpu
import phase3a

if __name__=="__main__":
    pilot_cpu.THREADS=8
    phase3a.main()
