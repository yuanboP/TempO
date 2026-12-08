#!/usr/bin/env bash
set -euo pipefail
cd /workspace/composer
git apply <<'PATCH'
diff --git a/doc/03-cli.md b/doc/03-cli.md
index 7d26cd38d..6a3047710 100644
--- a/doc/03-cli.md
+++ b/doc/03-cli.md
@@ -1010,6 +1010,11 @@ By default the command checks for the packages on packagist.org.
 * **--ignore-platform-req:** ignore a specific platform requirement(`php`,
   `hhvm`, `lib-*` and `ext-*`) and force the installation even if the local machine
   does not fulfill it. Multiple requirements can be ignored via wildcard.
+* **--require:** Require additional package(s) to be added to composer.json after
+  installing the project. If a lock file is present it will be deleted and an
+  update will be run instead of install. Can be specified multiple times for
+  multiple packages. Should be in format `foo/bar:1.0.0` format if you want to
+  specify a constraint.
 * **--ask:** Ask the user to provide a target directory for the new project.
 
 ## dump-autoload / dumpautoload
diff --git a/src/Composer/Command/CreateProjectCommand.php b/src/Composer/Command/CreateProjectCommand.php
index 7dd286739..637009232 100644
--- a/src/Composer/Command/CreateProjectCommand.php
+++ b/src/Composer/Command/CreateProjectCommand.php
@@ -46,6 +46,7 @@
 use Composer\Util\ProcessExecutor;
 use Composer\Package\Version\VersionParser;
 use Composer\Advisory\Auditor;
+use Composer\Package\Loader\ArrayLoader;
 
 /**
  * Install a package as new project into new directory.
@@ -80,6 +81,7 @@ protected function configure(): void
                 new InputOption('repository', null, InputOption::VALUE_REQUIRED | InputOption::VALUE_IS_ARRAY, 'Add custom repositories to look the package up, either by URL or using JSON arrays'),
                 new InputOption('repository-url', null, InputOption::VALUE_REQUIRED, 'DEPRECATED: Use --repository instead.'),
                 new InputOption('add-repository', null, InputOption::VALUE_NONE, 'Add the custom repository in the composer.json. If a lock file is present it will be deleted and an update will be run instead of install.'),
+                new InputOption('require', null,  InputOption::VALUE_REQUIRED | InputOption::VALUE_IS_ARRAY, 'Require additional package(s) to composer.json after installing the project. If a lock file is present it will be deleted and an update will be run instead of install.'),
                 new InputOption('dev', null, InputOption::VALUE_NONE, 'Enables installation of require-dev packages (enabled by default, only present for BC).'),
                 new InputOption('no-dev', null, InputOption::VALUE_NONE, 'Disables installation of require-dev packages.'),
                 new InputOption('no-custom-installers', null, InputOption::VALUE_NONE, 'DEPRECATED: Use no-plugins instead.'),
@@ -168,16 +170,18 @@ protected function execute(InputInterface $input, OutputInterface $output): int
             $input->getOption('no-install'),
             $this->getPlatformRequirementFilter($input),
             !$input->getOption('no-secure-http'),
-            $input->getOption('add-repository')
+            $input->getOption('add-repository'),
+            $input->getOption('require')
         );
     }
 
     /**
      * @param string|array<string>|null $repositories
+     * @param array<string> $requiredPackages
      *
      * @throws \Exception
      */
-    public function installProject(IOInterface $io, Config $config, InputInterface $input, ?string $packageName = null, ?string $directory = null, ?string $packageVersion = null, ?string $stability = 'stable', bool $preferSource = false, bool $preferDist = false, bool $installDevPackages = false, $repositories = null, bool $disablePlugins = false, bool $disableScripts = false, bool $noProgress = false, bool $noInstall = false, ?PlatformRequirementFilterInterface $platformRequirementFilter = null, bool $secureHttp = true, bool $addRepository = false): int
+    public function installProject(IOInterface $io, Config $config, InputInterface $input, ?string $packageName = null, ?string $directory = null, ?string $packageVersion = null, ?string $stability = 'stable', bool $preferSource = false, bool $preferDist = false, bool $installDevPackages = false, $repositories = null, bool $disablePlugins = false, bool $disableScripts = false, bool $noProgress = false, bool $noInstall = false, ?PlatformRequirementFilterInterface $platformRequirementFilter = null, bool $secureHttp = true, bool $addRepository = false, array $requiredPackages = []): int
     {
         $oldCwd = Platform::getCwd();
 
@@ -198,11 +202,8 @@ public function installProject(IOInterface $io, Config $config, InputInterface $input, ?string $packageName = null, ?string $directory = null, ?string $packageVersion = null, ?string $stability = 'stable', bool $preferSource = false, bool $preferDist = false, bool $installDevPackages = false, $repositories = null, bool $disablePlugins = false, bool $disableScripts = false, bool $noProgress = false, bool $noInstall = false, ?PlatformRequirementFilterInterface $platformRequirementFilter = null, bool $secureHttp = true, bool $addRepository = false, array $requiredPackages = []): int
             $installedFromVcs = false;
         }
 
-        if ($repositories !== null && $addRepository && is_file('composer.lock')) {
-            unlink('composer.lock');
-        }
-
         $composer = $this->createComposerInstance($input, $io, null, $disablePlugins, $disableScripts);
+        $flushLockFile = false;
 
         // add the repository to the composer.json and use it for the install run later
         if ($repositories !== null && $addRepository) {
@@ -220,11 +221,35 @@ public function installProject(IOInterface $io, Config $config, InputInterface $input, ?string $packageName = null, ?string $directory = null, ?string $packageVersion = null, ?string $stability = 'stable', bool $preferSource = false, bool $preferDist = false, bool $installDevPackages = false, $repositories = null, bool $disablePlugins = false, bool $disableScripts = false, bool $noProgress = false, bool $noInstall = false, ?PlatformRequirementFilterInterface $platformRequirementFilter = null, bool $secureHttp = true, bool $addRepository = false, array $requiredPackages = []): int
                 } else {
                     $configSource->addRepository($name, $repoConfig, false);
                 }
+                $flushLockFile = true;
 
                 $composer = $this->createComposerInstance($input, $io, null, $disablePlugins);
             }
         }
 
+        // add packages to be installed in package.json
+        if (\count($requiredPackages) > 0) {
+            $configSource = new JsonConfigSource(new JsonFile('composer.json'));
+            $flushLockFile = true;
+
+            foreach ($requiredPackages as $nameColonConstraint) {
+                $nameColonConstraintExploded = explode(':', $nameColonConstraint);
+                $nameColonConstraintExploded[1] = $nameColonConstraintExploded[1] ?? '*';
+
+                $configSource->addLink(
+                    'require',
+                    $nameColonConstraintExploded[0],
+                    $nameColonConstraintExploded[1]
+                );
+            }
+
+            $composer = $this->createComposerInstance($input, $io, null, $disablePlugins);
+        }
+
+        if ($flushLockFile && is_file('composer.lock')) {
+            unlink('composer.lock');
+        }
+
         $process = $composer->getLoop()->getProcessExecutor();
         $fs = new Filesystem($process);
 
PATCH
