/*-------------------------------------------------------------------------
 *
 * pcp_stubs.c
 *      PostgreSQL connection pooler and load balancer
 *
 * Copyright (c) 2003-2021 PgPool Global Development Group
 * Copyright (c) 2024-2025, pgElephant, Inc.
 *
 *-------------------------------------------------------------------------
 */
#include <signal.h>
#include <unistd.h>

#include "pool.h"
#include "utils/pool_signal.h"
#include "utils/elog.h"

/*
 * Stub for pcp_main - PCP worker main function
 * PCP functionality replaced by REST API via bctl
 */
void pcp_main(int *fds)
{
	pid_t		parent = getppid();

	ereport(LOG,
			(errmsg("PCP protocol has been replaced with REST API"),
			 errdetail("Use bctl utility to manage pgbalancer"),
			 errhint("See documentation for bctl usage")));

	/*
	 * PCP is disabled, but the caller does not expect a return: the child
	 * would run on as a second main process with its own REST API server and
	 * workers. Wait until the parent stops us (SIGUSR1: restart request).
	 */
	signal(SIGTERM, SIG_DFL);
	signal(SIGINT, SIG_DFL);
	signal(SIGQUIT, SIG_DFL);
	signal(SIGUSR1, SIG_DFL);
	signal(SIGUSR2, SIG_IGN);
	signal(SIGHUP, SIG_IGN);
	signal(SIGCHLD, SIG_DFL);
	POOL_SETMASK(&UnBlockSig);

	while (getppid() == parent)
		sleep(5);
	_exit(0);
}

/*
 * Stub for send_to_pcp_frontend
 * No-op since PCP is replaced by REST API
 */
int send_to_pcp_frontend(char *data, int len, bool flush)
{
	/* No-op: PCP communication disabled */
	return 0;
}

/*
 * Stub for pcp_frontend_exists
 * Always returns false since PCP is disabled
 */
int pcp_frontend_exists(void)
{
	/* PCP frontends don't exist anymore */
	return 0;
}

/*
 * Stub for pcp_worker_wakeup_request
 * No-op since PCP worker doesn't exist
 */
void pcp_worker_wakeup_request(void)
{
	/* No-op: PCP worker disabled */
}

