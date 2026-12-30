%global user %{name}
%global group %{name}

# Python modules not available in EL
%if 0%{?rhel}
%global bundled babelfish guessit hachoir rarfile rebulk
%endif

Name:           sabnzbd
Version:        5.2.1
Release:        1%{?dist}
Summary:        The automated Usenet download tool
%if 0%{?rhel}
License:        GPL-2.0-or-later AND GPL-2.0-only AND LGPL-3.0-or-later AND BSD-3-Clause AND ISC AND MIT
%else
License:        GPL-2.0-or-later
%endif
URL:            https://sabnzbd.org/
BuildArch:      noarch

Source0:        https://github.com/%{name}/%{name}/archive/%{version}.tar.gz#/%{name}-%{version}.tar.gz
Source1:        config.ini
Source10:       %{name}.service
Source11:       %{name}.xml
Source12:       %{name}.sysusers.conf
# Used only in EL, same versions as in requirements.txt:
Source20:       https://files.pythonhosted.org/packages/py3/b/babelfish/babelfish-0.6.1-py3-none-any.whl
Source21:       https://files.pythonhosted.org/packages/py3/g/guessit/guessit-4.5.5-py3-none-any.whl
Source22:       https://files.pythonhosted.org/packages/py3/h/hachoir/hachoir-3.4.0-py3-none-any.whl
Source23:       https://files.pythonhosted.org/packages/py3/r/rarfile/rarfile-4.5-py3-none-any.whl
Source24:       https://files.pythonhosted.org/packages/py3/r/rebulk/rebulk-6.0.3-py3-none-any.whl

BuildRequires:  firewalld-filesystem
BuildRequires:  python3-devel
BuildRequires:  systemd-rpm-macros

Requires:       7zip
Requires:       firewalld-filesystem
Requires(post): firewalld-filesystem
Requires:       rar

Requires:       python3dist(apprise)
Requires:       python3dist(certifi)
Requires:       python3dist(charset-normalizer)
Requires:       python3dist(configobj)
Requires:       python3dist(cryptography)
Requires:       python3dist(ct3)
Requires:       python3dist(feedparser)
Requires:       python3dist(httptools)
Requires:       python3dist(itsdangerous)
Requires:       python3dist(more-itertools)
Requires:       python3dist(puremagic)
Requires:       python3dist(pysocks)
Requires:       python3dist(python-dateutil)
Requires:       python3dist(python-multipart)
Requires:       python3dist(requests)
# Trailing zeros are dropped in the provides
Requires:       python3dist(sabctools) = 10.5
Requires:       python3dist(starlette)
Requires:       python3dist(uvicorn)
%if 0%{?rhel}
Requires(pre):  shadow-utils
Provides:       bundled(python3dist(babelfish)) = 0.6.1
Provides:       bundled(python3dist(guessit)) = 4.5.5
Provides:       bundled(python3dist(hachoir)) = 3.4
Provides:       bundled(python3dist(rarfile)) = 4.5
Provides:       bundled(python3dist(rebulk)) = 6.0.3
%else
Requires:       python3dist(babelfish)
Requires:       python3dist(guessit)
Requires:       python3dist(hachoir)
Requires:       python3dist(rarfile)
Requires:       python3dist(rebulk)
%endif

%description
It's totally free, easy to use, and works practically everywhere. SABnzbd makes
Usenet as simple and streamlined as possible by automating everything we can.
All you have to do is add an .nzb. SABnzbd takes over from there, where it will
be automatically downloaded, verified, repaired, extracted and filed away with
zero human interaction. SABnzbd offers an easy setup wizard and has
self-analysis tools to verify your setup.

%prep
%autosetup

# The distribution's feedparser uses sgmllib3k, notify2 needs a desktop session
sed -i -E \
    -e '/^(feedparser-sgmllib|notify2)==/d' \
    -e '/^sabctools/!s/==[^;#[:space:]]+//' \
    requirements.txt

%if 0%{?rhel}
for module in %{bundled}; do
    sed -i "/^$module/d" requirements.txt
    %{python3} -m zipfile -e %{_sourcedir}/$module-*.whl .
done
%endif

# Only SABnzbd.py is meant to be executed
find sabnzbd -name '*.py' -exec sed -i '1{/^#!/d}' {} +
find interfaces -type f -exec chmod 644 {} +

%generate_buildrequires
%pyproject_buildrequires -N requirements.txt

%build
%{python3} tools/make_mo.py

%install
mkdir -p %{buildroot}%{_datadir}/%{name}
mkdir -p %{buildroot}%{_sharedstatedir}/%{name}
mkdir -p %{buildroot}%{_localstatedir}/log/%{name}

cp -fr SABnzbd.py sabnzbd interfaces icons email locale %{buildroot}%{_datadir}/%{name}
%if 0%{?rhel}
for module in %{bundled}; do
    cp -fr $module* %{buildroot}%{_datadir}/%{name}
done
%endif

%py_byte_compile %{python3} %{buildroot}%{_datadir}/%{name}

install -m 0644 -p -D %{SOURCE1} %{buildroot}%{_sysconfdir}/%{name}/config.ini
install -m 0644 -p -D %{SOURCE10} %{buildroot}%{_unitdir}/%{name}.service
install -m 0644 -p -D %{SOURCE11} %{buildroot}%{_prefix}/lib/firewalld/services/%{name}.xml
install -m 0644 -p -D %{SOURCE12} %{buildroot}%{_sysusersdir}/%{name}.conf
install -m 0644 -p -D linux/sabnzbd.bash-completion \
    %{buildroot}%{_datadir}/bash-completion/completions/SABnzbd.py

%find_lang SABnzbd

%check
# Loads all the required modules
%{python3} SABnzbd.py --version

%if 0%{?rhel}
%pre
%sysusers_create_compat %{SOURCE12}
%endif

%post
%systemd_post %{name}.service
%firewalld_reload

%preun
%systemd_preun %{name}.service

%postun
%systemd_postun_with_restart %{name}.service

%files -f SABnzbd.lang
%license LICENSE.txt COPYRIGHT.txt GPL2.txt GPL3.txt licenses
%doc README.md README.mkd
%attr(750,%{user},%{group}) %{_sharedstatedir}/%{name}
%dir %attr(750,%{user},%{group}) %{_sysconfdir}/%{name}
%config(noreplace) %attr(640,%{user},%{group}) %{_sysconfdir}/%{name}/config.ini
%{_datadir}/%{name}
%{_datadir}/bash-completion/completions/SABnzbd.py
%{_prefix}/lib/firewalld/services/%{name}.xml
%{_sysusersdir}/%{name}.conf
%{_unitdir}/%{name}.service
%attr(750,%{user},%{group}) %{_localstatedir}/log/%{name}

%changelog
* Wed Dec 30 2026 Simone Caronni <negativo17@gmail.com> - 5.2.1-1
- Update to 5.2.1.

* Sat Dec 26 2026 Simone Caronni <negativo17@gmail.com> - 5.2.0-1
- Update to 5.2.0.
- Build for EL 10, bundling the missing Python modules.
- Drop par2cmdline requirement, now part of sabctools, and require 7zip.
- Restart the service on failure and do not try to launch a browser.
- Use port 8085 in the default configuration, as in the firewalld service.
- Do not make the configuration file world readable.

* Fri Sep 11 2026 Simone Caronni <negativo17@gmail.com> - 5.1.3-3
- Fix python runtime dependencies.

* Fri Sep 11 2026 Simone Caronni <negativo17@gmail.com> - 5.1.3-2
- Derive the requirements from the upstream file instead of carrying a copy.

* Wed Sep 09 2026 Simone Caronni <negativo17@gmail.com> - 5.1.3-1
- Update to 5.1.3.

* Fri Jul 03 2026 Simone Caronni <negativo17@gmail.com> - 5.0.4-1
- Update to 5.0.4.

* Mon May 18 2026 Simone Caronni <negativo17@gmail.com> - 5.0.3-1
- Update to 5.0.3.

* Sun May 10 2026 Simone Caronni <negativo17@gmail.com> - 5.0.1-1
- Update to 5.0.1.

* Mon Apr 27 2026 Simone Caronni <negativo17@gmail.com> - 4.5.5-2
- Require python3-rarfile.

* Thu Nov 20 2025 Simone Caronni <negativo17@gmail.com> - 4.5.5-1
- Update to 4.5.5.
- Switch to sysusers.d mechanism.

* Tue Sep 02 2025 Simone Caronni <negativo17@gmail.com> - 4.5.3-1
- Update to 4.5.3.

* Fri Aug 01 2025 Simone Caronni <negativo17@gmail.com> - 4.5.2-1
- Update to 4.5.2.

* Wed Apr 16 2025 Simone Caronni <negativo17@gmail.com> - 4.5.1-1
- Update to 4.5.1.

* Fri Dec 27 2024 Simone Caronni <negativo17@gmail.com> - 4.4.1-1
- Update to 4.4.1.

* Fri Dec 13 2024 Simone Caronni <negativo17@gmail.com> - 4.4.0-1
- Update to 4.4.0.

* Sun Aug 25 2024 Simone Caronni <negativo17@gmail.com> - 4.3.3-1
- Update to 4.3.3.

* Fri Jun 28 2024 Simone Caronni <negativo17@gmail.com> - 4.3.2-2
- Drop Appstream metadata.

* Mon Jun 24 2024 Simone Caronni <negativo17@gmail.com> - 4.3.2-1
- Update to 4.3.2.

* Mon Jun 24 2024 Simone Caronni <negativo17@gmail.com> - 4.3.1-2
- Use python automatic requirements.

* Mon May 13 2024 Simone Caronni <negativo17@gmail.com> - 4.3.1-1
- Update to 4.3.1.

* Tue Mar 12 2024 Simone Caronni <negativo17@gmail.com> - 4.2.3-1
- Update to 4.2.3.

* Thu Feb 22 2024 Simone Caronni <negativo17@gmail.com> - 4.2.2-2
- Update requirements.

* Wed Jan 31 2024 Simone Caronni <negativo17@gmail.com> - 4.2.2-1
- Update to 4.2.2.

* Sat Jan 06 2024 Simone Caronni <negativo17@gmail.com> - 4.2.1-1
- Update to 4.2.1.

* Sat Jan 06 2024 Simone Caronni <negativo17@gmail.com> - 4.2.0-1
- Update to 4.2.0.

* Sat Nov 11 2023 Simone Caronni <negativo17@gmail.com> - 4.1.0-2
- Adjust requirements.

* Fri Nov 10 2023 Simone Caronni <negativo17@gmail.com> - 4.1.0-1
- Update to 4.1.0.

* Fri Nov 10 2023 Simone Caronni <negativo17@gmail.com> - 4.0.3-2
- Adjust requirements.

* Tue Jul 11 2023 Simone Caronni <negativo17@gmail.com> - 4.0.3-1
- Update to 4.0.3.

* Mon Jun 12 2023 Simone Caronni <negativo17@gmail.com> - 4.0.2-1
- Update to 4.0.2.

* Sat May 27 2023 Simone Caronni <negativo17@gmail.com> - 4.0.1-1
- Update to 4.0.1.
- Trim changelog.

* Mon Feb 06 2023 Simone Caronni <negativo17@gmail.com> - 3.7.2-1
- Update to 3.7.2.
- Add AppData information.
- Add bash completion.
- Expand systemd unit.

* Sun Nov 06 2022 Simone Caronni <negativo17@gmail.com> - 3.7.0-1
- Update to 3.7.0.

* Sun Sep 25 2022 Simone Caronni <negativo17@gmail.com> - 3.6.1-1
- Update to 3.6.1.

* Thu Jun 16 2022 Simone Caronni <negativo17@gmail.com> - 3.6.0-1
- Update to 3.6.0.

* Thu Mar 24 2022 Simone Caronni <negativo17@gmail.com> - 3.5.3-1
- Update to 3.5.3.

* Thu Mar 10 2022 Simone Caronni <negativo17@gmail.com> - 3.5.2-1
- Update to 3.5.2.

* Fri Feb 25 2022 Simone Caronni <negativo17@gmail.com> - 3.5.1-1
- Update to 3.5.1.

* Fri Feb 04 2022 Simone Caronni <negativo17@gmail.com> - 3.5.0-1
- Update to 3.5.0.
