%define PG_VER @pgver@
%define PG_NUM %(echo %PG_VER | grep -o '[0-9][0-9]' | head -1)
# 1C edition from p11 (postgresqlNN-1C): its libpq/ecpg packages are libpq5-NN-1C-devel
%define PG_1C %(echo %PG_VER | grep -q -- "-1C$" && echo "-1C" || :)
%define PG_PREFIX %([[ %PG_VER =~ "pro" ]] && echo "/opt/pgpro/1c-%PG_NUM" || echo "%_usr")
%define PG_LIB %([[ %PG_VER =~ "pro" ]] && echo "%PG_PREFIX/lib" || echo "%_libdir/pgsql")
%define PG_DATADIR %([[ %PG_VER =~ "pro" ]] && echo "%PG_PREFIX/share" || echo "%_datadir/pgsql")
%define PG_PRO %([[ %PG_VER =~ "pro" ]] && echo 1 || echo 0)
%define sname pgbalancer
# upstream: pcp_stubs.c and recovery.c disagree on pcp_worker_wakeup_request (LTO error)
%define optflags_lto %nil
%if %PG_PRO
%set_verify_elf_method rpath=relaxed
%endif

Name:           %PG_VER-%sname
Summary:        Modern PostgreSQL %{PG_VER} connection pooler with REST API and YAML configuration
Version:        1.0.0
Release:        alt2
Packager:	antioff <nobody@altlinux.org>
License:        MIT
URL:            https://github.com/pgelephant/pgbalancer
Group:          Databases

Source0: %sname-%version.tar
Patch0: %sname-%version-%release.patch

BuildRequires:  libssl-devel
BuildRequires:  libpam0-devel
BuildRequires:  libldap-devel
BuildRequires:  libcurl-devel
BuildRequires:  libjson-c-devel
BuildRequires:  libpaho-mqtt-devel
BuildRequires:  libyaml-devel
BuildRequires:  flex bison
%if %PG_PRO
BuildRequires:  %PG_VER-devel
%else
BuildRequires:  %PG_VER-server-devel libpq5-%PG_NUM%PG_1C-devel
%endif

Requires:       %PG_VER-server
# pg_md5, pg_enc, pgproto, wd_cli, watchdog_setup are the same files as in pgpool-II
Conflicts:      %PG_VER-pgpool-II


%description
pgbalancer is a modern, production-ready PostgreSQL connection pooler and load
balancer built as a fork of pgpool-II. It provides a comprehensive REST API,
professional CLI tool (bctl) and YAML configuration.
Features:
- Modern REST API with 17 endpoints for complete cluster control
- Unified CLI tool (bctl) replacing fragmented pcp_* commands
- YAML configuration with validation
- Optional pgraft consensus integration for leader election
- AI-based load balancing algorithms
- JWT authentication for API security
- Connection pooling and load balancing
- Automatic failover and recovery
- Health monitoring and performance statistics
- Compatible with PostgreSQL 13, 14, 15, 16, 17, 18


%prep

%setup -q -n %sname-%version
%autopatch -p1
# upstream hardcodes -D_FORTIFY_SOURCE=2, p11 optflags use level 3
sed -i 's/-D_FORTIFY_SOURCE=2/-D_FORTIFY_SOURCE=3/' bctl/Makefile.am

%build
export PG_CONFIG=%PG_PREFIX/bin/pg_config
export PG_INCLUDE=$($PG_CONFIG --includedir)
export PG_LIB=$($PG_CONFIG --libdir)

%autoreconf
%if %PG_PRO
# Postgres Pro keeps libpq in %PG_PREFIX/lib (not in ld.so path): link with rpath to it
export LDFLAGS="$LDFLAGS -Wl,-rpath,%PG_PREFIX/lib"
%endif
%configure \
    --disable-static \
    $([ %PG_PRO -eq 1 ] || echo --disable-rpath) \
    --sysconfdir=%_sysconfdir/%sname \
    --with-pgsql=%PG_PREFIX \
    --with-pgsql-includedir=$($PG_CONFIG --includedir) \
    --with-pgsql-libdir=$($PG_CONFIG --libdir) \
    --with-openssl \
    --with-pam \
    --with-ldap

# parser sources (gram.c/gram.h) are generated, parallel make races
%make_build -j1 PG_CONFIG=$PG_CONFIG
%make_build PG_CONFIG=$PG_CONFIG -C bctl

%install
%makeinstall_std
mkdir -p %buildroot{%_logdir/%sname,%_runtimedir/%sname,%_localstatedir/%sname}
install -m 644 src/sample/pgbalancer.conf.sample %buildroot%_sysconfdir/%sname/pgbalancer.conf.sample
install -m 755 bctl/bctl %buildroot%_bindir/
rm -f %buildroot%_libdir/*.{a,la}


%pre
groupadd -r -f %sname >/dev/null 2>&1 ||:
useradd -r -g %sname -d %_localstatedir/%sname -s /dev/null \
	-c "pgBalancer daemon" %sname >/dev/null 2>&1 ||:

%files
%doc README.md
%dir %_sysconfdir/%sname
%config(noreplace) %_sysconfdir/%sname/*
%attr(750,%sname,%sname) %dir %_logdir/%sname
%attr(750,%sname,%sname) %dir %_runtimedir/%sname
%attr(750,%sname,%sname) %dir %_localstatedir/%sname
%_bindir/*
%_datadir/%sname


%changelog
* Fri Dec 18 2026 antioff <nobody@altlinux.org> 1.0.0-alt2
- p11 only: drop p10 _FORTIFY_SOURCE switch, use libpq5-NN-devel
- variants: postgresql17, postgresql18, postgresql18-1C, postgrespro-1c-18
- fix undefined PG_CONFIG, use %%configure/%%makeinstall_std
- create user in %%pre, own dirs via %%attr, drop manual Requires

* Wed Feb 04 2026 antioff <nobody@altlinux.org> 1.0.0-alt1
- Initial gear
* Thu Oct 24 2024 pgElephant Team <team@pgelephant.org> - 1.0.0-1
- Initial release
- Raft consensus implementation
- Automatic leader election
- Fast failover (2s timeout)
- Integration with pgbalancer

