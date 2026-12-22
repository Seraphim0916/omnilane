# Detached fake job for test_live_mailbox.sh. The launcher exits immediately;
# watch the case shell, not getppid(). Both children must survive leader TERM.
use strict;
use warnings;
use POSIX qw(setsid);

my ($dir, $mode, $pidfile, $ps, $owner) = @ARGV;
sub record {
    my ($name, $value) = @_;
    open my $file, '>', "$dir/$name" or die "$name: $!";
    print $file "$value\n";
    close $file or die "$name: $!";
}

sub hold_job {
    # Signal probes can be denied even for a live case in a sandbox. Only
    # ESRCH proves it is gone. Built-in sleep survives removal of offline PATH.
    while (-d $dir) {
        last if !kill(0, $owner) && $!{ESRCH};
        sleep 1;
    }
    exit 0;
}

$SIG{ALRM} = 'DEFAULT';
alarm 120;
setsid() or die "setsid: $!";
$SIG{TERM} = 'IGNORE';
for my $separate (0, 1) {
    my $pid = fork();
    defined $pid or die "fork: $!";
    if (!$pid) {
        alarm 120;  # alarms are not inherited across fork
        if ($separate) { setsid() or die "setsid: $!"; }
        hold_job();
    }
    record('session', $pid) if $separate;
}
$SIG{TERM} = sub { exit 0 } if $mode eq 'exit';
if ($pidfile eq 'pid') {
    local $ENV{TZ} = 'UTC';
    local $ENV{LC_ALL} = 'C';
    open my $list, '-|', $ps, '-o', 'lstart=', '-p', $$ or die "ps: $!";
    my $start = <$list> // '';
    close $list;
    $start =~ s/^\s+|\s+$//g;
    record('pid.start', $start);
    record('pid.tmp', $$);
    rename "$dir/pid.tmp", "$dir/pid" or die "pid: $!";
}
record('ready', $$);
hold_job();
